import { useEffect, useRef, useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { useNavigate } from "react-router-dom";
import SignalRing from "../three/SignalRing.jsx";
import { api } from "../api.js";
import ConnectionLost from "./ConnectionLost.jsx";
import { loadFaceLandmarker, detectFrame } from "../lib/faceLandmarker.js";
import { computeEAR } from "../lib/ear.js";
import { yawPitchFromMatrix } from "../lib/pose.js";
import { trackPitch } from "../lib/pitchTracker.js";

const CHALLENGE_LABELS = {
  look_left: "Look left",
  look_right: "Look right",
  look_up: "Look up",
  look_down: "Look down",
};

// How long the face-landmark / pose-tracking window runs. Longer than the
// backend's bare minimums (30 EAR frames, 10 pose frames) on purpose: a
// live human blinks roughly every 2-10 seconds, and a too-short window
// risks a false "no blink observed" on a genuine user who simply hadn't
// blinked yet. This is a real, named trade-off (README §10), not a solved
// problem -- a longer window reduces false positives but makes the demo
// slower.
const FACE_CAPTURE_MS = 4000;

/**
 * The main input screen. Collects four real signals from the live
 * getUserMedia stream -- frame-arrival timestamps (capture integrity),
 * an EAR series and a head-pose series from MediaPipe FaceLandmarker
 * (face liveness + challenge-response), and a pitch contour via Web Audio
 * autocorrelation (voice authenticity) -- and defers entirely to the same
 * backend pipeline the test suite already exercises. No decision logic
 * lives in this file.
 */
export default function LiveSession({ stream, deviceLabel }) {
  const videoRef = useRef(null);
  const navigate = useNavigate();
  const [phase, setPhase] = useState("checking"); // checking | challenge | done
  const [sessionId, setSessionId] = useState(null);
  const [challenge, setChallenge] = useState(null);
  const [connectionLost, setConnectionLost] = useState(false);
  const [retrying, setRetrying] = useState(false);
  const [lastKnown, setLastKnown] = useState(null); // {result, updatedAt} -- survives a real connection drop
  const [arrivalsCache, setArrivalsCache] = useState(null);
  const [telemetryCache, setTelemetryCache] = useState(null);
  const [deviceLabelCache, setDeviceLabelCache] = useState(deviceLabel);
  const [bindingTag, setBindingTag] = useState(null);
  const [signalStatus, setSignalStatus] = useState({
    face: "pending", // pending | running | ok | unavailable
    voice: "pending",
  });

  useEffect(() => {
    if (!stream) {
      navigate("/connect");
      return;
    }
    if (videoRef.current) videoRef.current.srcObject = stream;

    let cancelled = false;

    async function collectJitter() {
      const arrivals = [];
      const video = videoRef.current;
      const start = performance.now();
      // Bug found by tracing this function's wait condition against its
      // two siblings below: collectFaceTelemetry and collectVoiceTelemetry
      // both bail out after FACE_CAPTURE_MS no matter what, but this one
      // waited purely for a frame COUNT (60) with no time limit at all. A
      // stalled feed -- camera unplugged mid-session, tab backgrounded
      // (browsers throttle rVFC/rAF in background tabs), or a struggling
      // virtual camera that stops delivering frames -- would never reach
      // 60 frames, so this Promise would never resolve, and since all
      // three collectors run inside one Promise.all, the WHOLE session
      // would hang on the "challenge" screen forever with no error shown.
      // Capping this at twice the face/voice window gives a slow-but-real
      // camera room to finish normally while still guaranteeing the
      // session can't hang indefinitely.
      const JITTER_CAPTURE_TIMEOUT_MS = FACE_CAPTURE_MS * 2;

      await new Promise((resolve) => {
        let settled = false;
        const finish = () => {
          if (settled) return;
          settled = true;
          clearTimeout(timeoutId);
          resolve();
        };
        const timeoutId = setTimeout(finish, JITTER_CAPTURE_TIMEOUT_MS);

        function onFrame(_now, metadata) {
          if (settled) return;
          arrivals.push(metadata.mediaTime ?? (performance.now() - start) / 1000);
          if (arrivals.length < 60 && !cancelled) {
            video.requestVideoFrameCallback(onFrame);
          } else {
            finish();
          }
        }
        if (video.requestVideoFrameCallback) {
          video.requestVideoFrameCallback(onFrame);
        } else {
          const interval = setInterval(() => {
            if (settled) {
              clearInterval(interval);
              return;
            }
            arrivals.push((performance.now() - start) / 1000);
            if (arrivals.length >= 60) {
              clearInterval(interval);
              finish();
            }
          }, 1000 / 30);
        }
      });
      return arrivals;
    }

    async function collectFaceTelemetry() {
      try {
        const landmarker = await loadFaceLandmarker();
        if (cancelled) return { ear_series: [], pose_series: [] };

        const video = videoRef.current;
        const earSeries = [];
        const poseSeries = [];
        const start = performance.now();

        await new Promise((resolve) => {
          function tick() {
            if (cancelled || performance.now() - start >= FACE_CAPTURE_MS) {
              resolve();
              return;
            }
            const detected = detectFrame(landmarker, video, performance.now());
            if (detected) {
              earSeries.push(computeEAR(detected.landmarks));
              if (detected.matrix) {
                const { yaw_deg, pitch_deg } = yawPitchFromMatrix(detected.matrix);
                poseSeries.push([yaw_deg, pitch_deg]);
              }
            }
            requestAnimationFrame(tick);
          }
          tick();
        });

        return { ear_series: earSeries, pose_series: poseSeries };
      } catch (e) {
        // MediaPipe failed to load (offline, blocked CDN, unsupported
        // browser) -- this pillar simply has no telemetry this request,
        // same as if the client were older and didn't send it at all.
        return { ear_series: [], pose_series: [] };
      }
    }

    async function collectVoiceTelemetry() {
      try {
        const contour = await trackPitch(stream, { durationMs: FACE_CAPTURE_MS });
        return cancelled ? [] : contour;
      } catch (e) {
        return [];
      }
    }

    async function run() {
      const { session_id, binding_tag, challenge: issuedChallenge } = await api.startSession();
      if (cancelled) return;
      setSessionId(session_id);
      setBindingTag(binding_tag);
      setChallenge(issuedChallenge);
      setPhase("challenge");
      setSignalStatus({ face: "running", voice: "running" });

      const [arrivals, faceTelemetry, f0_contour] = await Promise.all([
        collectJitter(),
        collectFaceTelemetry(),
        collectVoiceTelemetry(),
      ]);
      if (cancelled) return;

      const telemetry = {
        ear_series: faceTelemetry.ear_series.length ? faceTelemetry.ear_series : null,
        pose_series: faceTelemetry.pose_series.length ? faceTelemetry.pose_series : null,
        f0_contour: f0_contour.length ? f0_contour : null,
      };

      setArrivalsCache(arrivals);
      setTelemetryCache(telemetry);
      setDeviceLabelCache(deviceLabel);
      setSignalStatus({
        face: faceTelemetry.ear_series.length ? "ok" : "unavailable",
        voice: f0_contour.length ? "ok" : "unavailable",
      });

      try {
        const result = await api.submitSignal(session_id, deviceLabel, arrivals, telemetry);
        if (cancelled) return;
        setLastKnown({ result, updatedAt: Date.now() });
        setPhase("done");
        navigate("/result", { state: { result, sessionId: session_id } });
      } catch (e) {
        // Real failure path: the backend being unreachable (stopped,
        // network drop) is caught here, not simulated -- stop the uvicorn
        // process mid-session to see this fire for real.
        if (!cancelled) setConnectionLost(true);
      }
    }

    run();
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [stream]);

  async function handleRetry() {
    if (!sessionId || !arrivalsCache) return;
    setRetrying(true);
    try {
      const result = await api.submitSignal(sessionId, deviceLabelCache, arrivalsCache, telemetryCache ?? {});
      setLastKnown({ result, updatedAt: Date.now() });
      setConnectionLost(false);
      navigate("/result", { state: { result, sessionId } });
    } catch (e) {
      // Still down -- stay on the degraded screen, just stop the spinner.
    } finally {
      setRetrying(false);
    }
  }

  if (connectionLost) {
    return (
      <ConnectionLost
        lastResult={lastKnown?.result}
        lastUpdated={lastKnown?.updatedAt}
        onRetry={handleRetry}
        retrying={retrying}
      />
    );
  }

  const ringColor = "#38E8E0";

  return (
    <div className="flex-1 bg-surface flex flex-col justify-between px-8 py-6 min-w-0">
      <div className="flex-1 flex flex-col items-center justify-center gap-6 max-w-4xl w-full mx-auto">
        <div className="relative w-full max-w-[820px]">
          <SignalRing color={ringColor} intensity={0.3} />
          <motion.div
            className="pointer-events-none absolute -inset-[3px] rounded-lg border-2 border-primary/80"
            animate={{ opacity: [0.45, 1, 0.45], scale: [1, 1.003, 1] }}
            transition={{ duration: 3, repeat: Infinity, ease: "easeInOut" }}
            style={{ boxShadow: "0 0 20px rgba(56,232,224,0.18)" }}
          />
          <div className="relative w-full aspect-video rounded-md overflow-hidden bg-surface-container border border-primary/60">
            <video ref={videoRef} autoPlay muted playsInline className="w-full h-full object-cover" />

            {phase === "challenge" && challenge && (
              <motion.div
                initial={{ opacity: 0, y: -8 }}
                animate={{ opacity: 1, y: 0 }}
                className="absolute top-3 left-1/2 -translate-x-1/2 px-5 py-2 rounded-full bg-black/70 backdrop-blur text-white text-sm font-semibold tracking-wide"
              >
                {CHALLENGE_LABELS[challenge] ?? challenge}
              </motion.div>
            )}
          </div>
        </div>

        <div className="flex flex-wrap items-center justify-center gap-3">
          {[
            {
              key: "device",
              icon: "sensors",
              text: deviceLabelCache
                ? `Device label: "${deviceLabelCache}"`
                : "Device label: checking…",
            },
            {
              key: "jitter",
              icon: "graphic_eq",
              text:
                phase === "done"
                  ? "Jitter: evaluated"
                  : "Jitter: collecting live frame timestamps…",
            },
            {
              key: "face",
              icon: "visibility",
              text:
                signalStatus.face === "ok"
                  ? "Face liveness + challenge: captured"
                  : signalStatus.face === "unavailable"
                  ? "Face liveness + challenge: no face detected this session"
                  : signalStatus.face === "running"
                  ? "Face liveness + challenge: tracking…"
                  : "Face liveness + challenge: starting…",
            },
            {
              key: "voice",
              icon: "graphic_eq",
              text:
                signalStatus.voice === "ok"
                  ? "Voice authenticity: captured"
                  : signalStatus.voice === "unavailable"
                  ? "Voice authenticity: no mic signal this session"
                  : signalStatus.voice === "running"
                  ? "Voice authenticity: listening…"
                  : "Voice authenticity: starting…",
            },
            {
              key: "binding",
              icon: "verified_user",
              text: bindingTag ? `Session binding: ${bindingTag}` : "Session binding: issuing…",
            },
          ].map((chip) => (
            <motion.div
              key={chip.key}
              layout
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full bg-surface-container border border-outline-variant"
            >
              <span className="material-symbols-outlined text-[16px] text-primary">{chip.icon}</span>
              <span className="text-xs font-mono">{chip.text}</span>
            </motion.div>
          ))}
        </div>

        <AnimatePresence mode="wait">
          <motion.div
            key={phase}
            initial={{ opacity: 0, y: 6 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -6 }}
            transition={{ duration: 0.2 }}
            className="inline-flex items-center gap-3 px-6 py-4 rounded bg-surface-container border border-outline-variant"
          >
            <span className="material-symbols-outlined text-primary animate-spin text-xl">
              progress_activity
            </span>
            <h2 className="text-base font-medium">
              {phase === "checking"
                ? "Checking capture integrity…"
                : phase === "challenge"
                ? `Follow the prompt on screen${challenge ? ` — ${CHALLENGE_LABELS[challenge] ?? challenge}` : ""}…`
                : "Decision ready."}
            </h2>
          </motion.div>
        </AnimatePresence>
      </div>

      <div className="w-full flex items-center justify-end pt-3">
        <button
          onClick={() => navigate("/connect")}
          className="text-xs text-on-surface-variant hover:text-on-surface transition-colors"
        >
          Cancel session
        </button>
      </div>
    </div>
  );
}

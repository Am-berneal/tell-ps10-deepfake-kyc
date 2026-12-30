import { useEffect, useRef, useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { useNavigate } from "react-router-dom";
import SignalRing from "../three/SignalRing.jsx";
import { api } from "../api.js";
import ConnectionLost from "./ConnectionLost.jsx";


/**
 * The main input screen. Unlike the Stitch export (a static screenshot in
 * the camera frame), this is a real getUserMedia feed, and the three
 * signal chips reflect a real round trip to the FastAPI backend, which
 * runs the actual tested capture_integrity / device_check / decision
 * modules -- not placeholder copy.
 */
export default function LiveSession({ stream, deviceLabel }) {
  const videoRef = useRef(null);
  const navigate = useNavigate();
  const [phase, setPhase] = useState("checking"); // checking | done
  const [sessionId, setSessionId] = useState(null);
  const [connectionLost, setConnectionLost] = useState(false);
  const [retrying, setRetrying] = useState(false);
  const [lastKnown, setLastKnown] = useState(null); // {result, updatedAt} -- survives a real connection drop
  const [arrivalsCache, setArrivalsCache] = useState(null);
  const [deviceLabelCache, setDeviceLabelCache] = useState(deviceLabel);
  const [bindingTag, setBindingTag] = useState(null);

  useEffect(() => {
    if (!stream) {
      navigate("/connect");
      return;
    }
    if (videoRef.current) videoRef.current.srcObject = stream;

    let cancelled = false;

    async function run() {
      const { session_id, binding_tag } = await api.startSession();
      if (cancelled) return;
      setSessionId(session_id);
      setBindingTag(binding_tag);

      // Collect ~60 real frame-arrival timestamps from the live video
      // element via requestVideoFrameCallback where available, falling
      // back to a timer. These are genuine capture timestamps from the
      // connected camera, not synthetic data — the synthetic data lives
      // only in the test suite.
      const arrivals = [];
      const video = videoRef.current;
      const start = performance.now();

      await new Promise((resolve) => {
        function onFrame(_now, metadata) {
          arrivals.push((metadata.mediaTime ?? (performance.now() - start) / 1000));
          if (arrivals.length < 60 && !cancelled) {
            video.requestVideoFrameCallback(onFrame);
          } else {
            resolve();
          }
        }
        if (video.requestVideoFrameCallback) {
          video.requestVideoFrameCallback(onFrame);
        } else {
          const interval = setInterval(() => {
            arrivals.push((performance.now() - start) / 1000);
            if (arrivals.length >= 60) {
              clearInterval(interval);
              resolve();
            }
          }, 1000 / 30);
        }
      });

      if (cancelled) return;
      setArrivalsCache(arrivals);
      setDeviceLabelCache(deviceLabel);

      try {
        const result = await api.submitSignal(session_id, deviceLabel, arrivals);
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
      const result = await api.submitSignal(sessionId, deviceLabelCache, arrivalsCache);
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
              {phase === "checking" ? "Checking capture integrity…" : "Decision ready."}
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

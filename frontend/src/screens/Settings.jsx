import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import { api } from "../api.js";

const PILLAR_LABELS = {
  capture_integrity: "Capture Integrity",
  face_liveness: "Face Liveness",
  voice_authenticity: "Voice Authenticity",
  challenge_response: "Challenge-Response",
};

// All four pillars are real, tested backend implementations (see
// backend/README §3/§5), and as of this build the live session screen
// (frontend/src/screens/LiveSession.jsx) feeds all four from the actual
// camera/mic: MediaPipe FaceLandmarker for the EAR series and head-pose
// series, and a Web Audio autocorrelation tracker for the pitch contour
// -- not just capture_integrity's frame-arrival timestamps as before.
// The remaining honest gap: none of this has been run against a real
// face/voice in this build environment (no camera or mic here), so the
// pose axis-sign convention and EAR/jitter thresholds are unverified
// against real hardware (see README §10 and frontend/src/lib/pose.js's
// own calibration note) -- the decision logic itself is not in question.
const PILLAR_LIVE_CAPTURE_NOTE = {
  capture_integrity: null,
  face_liveness: "Backend logic is real (eye-blink timing). The live session now extracts a real EAR series from MediaPipe face landmarks; thresholds haven't been verified against a real camera yet.",
  voice_authenticity: "Backend logic is real (pitch-period jitter). The live session now extracts a real pitch contour from the mic via Web Audio autocorrelation; thresholds haven't been verified against real speech yet.",
  challenge_response: "Backend logic is real (server-issued look-direction challenge + pose compliance). The live session now extracts real yaw/pitch from MediaPipe's head-pose matrix; the left/right, up/down sign convention hasn't been verified against a real camera yet.",
};

export default function Settings() {
  const [settings, setSettings] = useState(null);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    api.getSettings().then(setSettings);
  }, []);

  if (!settings) return <div className="p-8 text-sm text-on-surface-variant">Loading…</div>;

  async function save(next) {
    setSettings(next);
    await api.updateSettings(next);
    setSaved(true);
    setTimeout(() => setSaved(false), 1200);
  }

  return (
    <div className="flex-1 p-8 max-w-xl">
      <h1 className="text-lg font-semibold mb-6">Pillars</h1>

      <div className="flex flex-col gap-1 mb-8">
        {Object.entries(PILLAR_LABELS).map(([key, label]) => {
          const enabled = settings.pillars_enabled[key];
          const liveCaptureNote = PILLAR_LIVE_CAPTURE_NOTE[key];
          return (
            <div
              key={key}
              className="flex flex-col gap-1 px-4 py-3 rounded bg-surface-container border border-outline-variant"
            >
              <div className="flex items-center justify-between">
                <span className="text-sm">{label}</span>
                <button
                  onClick={() =>
                    save({
                      ...settings,
                      pillars_enabled: { ...settings.pillars_enabled, [key]: !enabled },
                    })
                  }
                  className={`w-10 h-5 rounded-full relative transition-colors cursor-pointer ${
                    enabled ? "bg-primary" : "bg-surface-container-high"
                  }`}
                >
                  <motion.span
                    className="absolute top-0.5 w-4 h-4 rounded-full bg-white"
                    animate={{ left: enabled ? 22 : 2 }}
                    transition={{ type: "spring", stiffness: 500, damping: 30 }}
                  />
                </button>
              </div>
              {liveCaptureNote && (
                <p className="text-[11px] leading-snug text-on-surface-muted">{liveCaptureNote}</p>
              )}
            </div>
          );
        })}
      </div>

      <h2 className="text-sm font-semibold mb-2">Capture integrity sensitivity</h2>
      <p className="text-xs text-on-surface-muted mb-3">
        Calibrated threshold factor — lower is stricter (more escalations on
        noisy networks), higher is looser (may miss subtle spoofing).
      </p>
      <input
        type="range"
        min="0.05"
        max="1"
        step="0.05"
        value={settings.threshold_factor}
        onChange={(e) => save({ ...settings, threshold_factor: parseFloat(e.target.value) })}
        className="w-full accent-cyan-accent"
      />
      <div className="text-xs font-mono text-on-surface-variant mt-1">
        factor = {settings.threshold_factor.toFixed(2)}
      </div>

      {saved && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          className="text-xs text-success mt-4"
        >
          Saved.
        </motion.div>
      )}
    </div>
  );
}

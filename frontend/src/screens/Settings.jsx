import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import { api } from "../api.js";

const PILLAR_LABELS = {
  capture_integrity: "Capture Integrity",
  face_liveness: "Face Liveness",
  voice_authenticity: "Voice Authenticity",
  challenge_response: "Challenge-Response",
};

// All four pillars are real, tested backend implementations now (see
// backend/README §3/§5) -- none are a stub. The honest gap left is that
// this browser UI only collects live telemetry for capture_integrity
// today (RTP-style arrival timestamps via requestVideoFrameCallback).
// The other three run for real the moment a client supplies their
// telemetry (an EAR series, an f0 contour, a pose series) -- this UI
// just doesn't capture that from a live camera/mic yet. That's a known,
// stated roadmap item, not a missing feature in the decision logic.
const PILLAR_LIVE_CAPTURE_NOTE = {
  capture_integrity: null,
  face_liveness: "Backend logic is real (eye-blink timing). This UI doesn't extract live face-landmark data from the camera yet, so toggling this on won't change what the demo session sends.",
  voice_authenticity: "Backend logic is real (pitch-period jitter). This UI doesn't extract a live pitch contour from the mic yet, so toggling this on won't change what the demo session sends.",
  challenge_response: "Backend logic is real (server-issued look-direction challenge + pose compliance). This UI doesn't extract live head-pose data yet, so toggling this on won't change what the demo session sends.",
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

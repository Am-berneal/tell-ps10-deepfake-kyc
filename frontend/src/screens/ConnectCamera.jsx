import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import { useNavigate } from "react-router-dom";
import { checkDeviceLabelClientSide } from "../deviceLabelCheck.js";

export default function ConnectCamera({ onConnected }) {
  const [devices, setDevices] = useState([]);
  const [selected, setSelected] = useState("");
  const [error, setError] = useState("");
  const navigate = useNavigate();

  useEffect(() => {
    navigator.mediaDevices
      .enumerateDevices()
      .then((list) => {
        const cams = list.filter((d) => d.kind === "videoinput");
        setDevices(cams);
        if (cams[0]) setSelected(cams[0].deviceId);
      })
      .catch(() => setError("Could not list cameras — check browser permissions."));
  }, []);

  const selectedDevice = devices.find((d) => d.deviceId === selected);
  const labelHint = selectedDevice ? checkDeviceLabelClientSide(selectedDevice.label) : null;

  async function handleStart() {
    const videoConstraint = selected ? { deviceId: { exact: selected } } : true;
    try {
      let stream;
      try {
        // Audio is needed for the voice_authenticity pillar's live pitch
        // tracking. If the mic is denied or unavailable, fall back to
        // video-only below -- the session still runs, that one pillar
        // just has no telemetry this request (see backend/app.py's
        // honest "pillar_enabled_no_telemetry" distinction, not a crash).
        stream = await navigator.mediaDevices.getUserMedia({ video: videoConstraint, audio: true });
      } catch (audioErr) {
        stream = await navigator.mediaDevices.getUserMedia({ video: videoConstraint });
      }
      onConnected(stream, selectedDevice?.label || "");
      navigate("/live");
    } catch (e) {
      setError("Camera permission denied or unavailable.");
    }
  }

  return (
    <div className="flex-1 flex items-center justify-center bg-surface">
      <motion.div
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.35, ease: "easeOut" }}
        className="w-[480px] rounded-md border border-outline-variant bg-surface-container p-8 flex flex-col gap-4"
      >
        <h1 className="text-xl font-semibold">Connect your camera</h1>

        <select
          className="w-full bg-surface-container-high border border-outline-variant rounded px-3 py-2 text-sm"
          value={selected}
          onChange={(e) => setSelected(e.target.value)}
        >
          {devices.length === 0 && <option>No cameras found</option>}
          {devices.map((d) => (
            <option key={d.deviceId} value={d.deviceId}>
              {d.label || "Camera (label hidden until permission granted)"}
            </option>
          ))}
        </select>

        {labelHint && (
          <div className="flex items-center gap-2 text-xs">
            <span
              className={`w-2 h-2 rounded-full ${
                labelHint.suspicious ? "bg-warning" : "bg-on-surface-muted"
              }`}
            />
            <span className="text-on-surface-variant">
              {labelHint.suspicious
                ? `Device label: known virtual-camera signature ("${labelHint.matched}")`
                : "Device label: no known virtual-camera signature"}
            </span>
          </div>
        )}

        <button
          onClick={handleStart}
          className="w-full mt-2 py-2.5 rounded bg-primary text-on-primary font-medium text-sm hover:opacity-90 transition-opacity"
        >
          Start session
        </button>

        {error && <p className="text-xs text-error">{error}</p>}

        <p className="text-center text-xs text-on-surface-muted pt-2">
          We check the feed, not your face.
        </p>
      </motion.div>
    </div>
  );
}

// Mirrors backend/device_check.py's signature list so the UI can show an
// instant hint before the round trip to the server. The server-side check
// in device_check.py is still the one that decides the actual verdict —
// this is a UX hint only, never trusted on its own.
const KNOWN_VIRTUAL_CAMERA_LABELS = [
  "obs virtual camera",
  "obs-camera",
  "snap camera",
  "manycam",
  "camtwist",
  "xsplit vcam",
  "ndi virtual input",
  "droidcam",
  "iriun",
  "epoccam",
  "virtual-cam",
  "v4l2loopback",
];

export function checkDeviceLabelClientSide(label) {
  const normalized = (label || "").trim().toLowerCase();
  const match = KNOWN_VIRTUAL_CAMERA_LABELS.find((sig) => normalized.includes(sig));
  return { suspicious: Boolean(match), matched: match || null };
}

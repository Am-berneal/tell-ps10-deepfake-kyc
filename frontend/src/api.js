const BASE = "/api";

async function postJSON(path, body) {
  const res = await fetch(`${BASE}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) throw new Error(`${path} failed: ${res.status}`);
  return res.json();
}

async function getJSON(path) {
  const res = await fetch(`${BASE}${path}`);
  if (!res.ok) throw new Error(`${path} failed: ${res.status}`);
  return res.json();
}

export const api = {
  startSession: () => postJSON("/session/start", {}),
  submitSignal: (session_id, device_label, arrival_times_s) =>
    postJSON("/session/signal", { session_id, device_label, arrival_times_s }),
  verifyAudit: () => getJSON("/audit/verify"),
  auditLog: () => getJSON("/audit/log"),
  getSettings: () => getJSON("/settings"),
  updateSettings: (settings) => postJSON("/settings", settings),
};

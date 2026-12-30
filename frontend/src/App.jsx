import { useState } from "react";
import { Routes, Route, Navigate } from "react-router-dom";
import AppShell from "./components/AppShell.jsx";
import ConnectCamera from "./screens/ConnectCamera.jsx";
import LiveSession from "./screens/LiveSession.jsx";
import Result from "./screens/Result.jsx";
import History from "./screens/History.jsx";
import Settings from "./screens/Settings.jsx";

export default function App() {
  const [stream, setStream] = useState(null);
  const [deviceLabel, setDeviceLabel] = useState("");
  const [sessionId, setSessionId] = useState(null);

  return (
    <AppShell sessionId={sessionId}>
      <Routes>
        <Route path="/connect" element={
          <ConnectCamera onConnected={(s, label) => { setStream(s); setDeviceLabel(label); }} />
        } />
        <Route path="/live" element={<LiveSession stream={stream} deviceLabel={deviceLabel} />} />
        <Route path="/result" element={<Result />} />
        <Route path="/history" element={<History />} />
        <Route path="/settings" element={<Settings />} />
        <Route path="/" element={<Navigate to="/connect" replace />} />
      </Routes>
    </AppShell>
  );
}

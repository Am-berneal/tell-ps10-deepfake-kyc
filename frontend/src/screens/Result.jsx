import { motion } from "framer-motion";
import { useLocation, useNavigate } from "react-router-dom";
import SignalRing from "../three/SignalRing.jsx";

const VARIANTS = {
  allow: { label: "ALLOW", color: "#34D399", bg: "bg-success/10", text: "text-success",
           sub: "Session verified — no suspicious signals." },
  escalate: { label: "ESCALATE", color: "#FBBF24", bg: "bg-warning/10", text: "text-warning",
              sub: "Session flagged for manual review." },
  reject: { label: "REJECT", color: "#FFB4AB", bg: "bg-error/10", text: "text-error",
            sub: "Capture integrity check failed." },
};

export default function Result() {
  const { state } = useLocation();
  const navigate = useNavigate();

  if (!state?.result) {
    navigate("/connect");
    return null;
  }

  const { result } = state;
  const variant = VARIANTS[result.action] ?? VARIANTS.escalate;

  return (
    <div className="flex-1 flex flex-col items-center justify-center gap-6 px-8 py-6 max-w-3xl w-full mx-auto">
      <div className="relative w-full flex justify-center">
        <SignalRing color={variant.color} intensity={result.action === "reject" ? 0.9 : 0.2} />
        <motion.div
          initial={{ opacity: 0, scale: 0.9 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ type: "spring", stiffness: 180, damping: 18 }}
          className={`relative w-full text-center py-6 rounded-md border border-outline-variant ${variant.bg}`}
        >
          <div className={`text-3xl font-semibold tracking-tight ${variant.text}`}>{variant.label}</div>
          <div className="text-sm text-on-surface-variant mt-1">{variant.sub}</div>
        </motion.div>
      </div>

      <motion.div
        initial={{ opacity: 0, y: 8 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.15, duration: 0.25 }}
        className="w-full rounded-md border border-outline-variant bg-surface-container p-4 flex flex-col gap-2"
      >
        <div className="text-xs uppercase tracking-wide text-on-surface-muted mb-1">Reason codes</div>
        {result.reason_codes.length === 0 && (
          <div className="text-sm text-on-surface-variant">(none)</div>
        )}
        {result.reason_codes.map((code, i) => (
          <div key={i} className="font-mono text-xs text-on-surface-variant border-b border-outline-variant/40 pb-1 last:border-0">
            {code}
          </div>
        ))}
        <div className="text-[11px] text-on-surface-muted pt-2">
          Calibrated threshold: {result.calibrated_threshold_ms.toFixed(3)}ms · Audit entry {result.audit_entry_hash.slice(0, 12)}…
        </div>
      </motion.div>

      <div className="flex gap-3 w-full">
        <button
          onClick={() => navigate("/history")}
          className="flex-1 py-2.5 rounded border border-outline text-sm text-on-surface-variant hover:text-on-surface transition-colors"
        >
          View full session log
        </button>
        <button
          onClick={() => navigate("/connect")}
          className="flex-1 py-2.5 rounded bg-primary text-on-primary text-sm font-medium hover:opacity-90 transition-opacity"
        >
          Start new session
        </button>
      </div>
    </div>
  );
}

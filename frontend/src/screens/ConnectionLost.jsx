import { motion } from "framer-motion";

export default function ConnectionLost({ lastResult, lastUpdated, onRetry, retrying }) {
  return (
    <div className="flex-1 flex flex-col items-center justify-center gap-4 px-8 py-6 max-w-2xl mx-auto">
      <motion.div
        initial={{ opacity: 0, y: -8 }}
        animate={{ opacity: 1, y: 0 }}
        className="w-full flex items-center gap-3 px-4 py-3 rounded bg-warning/10 border border-warning/40"
      >
        <span className="material-symbols-outlined text-warning text-xl">schedule</span>
        <span className="text-sm text-on-surface">Connection lost — showing last verified state</span>
      </motion.div>

      {lastResult && (
        <div className="w-full rounded-md border border-outline-variant bg-surface-container p-4 opacity-60">
          <div className="text-xs uppercase tracking-wide text-on-surface-muted">Last known decision</div>
          <div className="text-lg font-semibold uppercase mt-1">{lastResult.action}</div>
          <div className="text-xs text-on-surface-muted mt-1">
            Last updated {lastUpdated ? new Date(lastUpdated).toLocaleTimeString() : "—"}
          </div>
        </div>
      )}

      <p className="text-xs text-on-surface-muted text-center">
        Session will resume automatically once connection returns.
      </p>

      <button
        onClick={onRetry}
        disabled={retrying}
        className="px-5 py-2 rounded border border-warning text-warning text-sm hover:bg-warning/10 transition-colors disabled:opacity-50"
      >
        {retrying ? "Retrying…" : "Retry connection now"}
      </button>
    </div>
  );
}

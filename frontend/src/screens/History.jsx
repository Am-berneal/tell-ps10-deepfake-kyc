import { useEffect, useMemo, useState } from "react";
import { api } from "../api.js";

export default function History() {
  const [entries, setEntries] = useState([]);
  const [valid, setValid] = useState(null);
  const [filter, setFilter] = useState("all");
  const [search, setSearch] = useState("");

  useEffect(() => {
    api.auditLog().then(setEntries);
    api.verifyAudit().then((r) => setValid(r.valid));
  }, []);

  const filtered = useMemo(() => {
    return entries.filter((e) => {
      if (filter !== "all" && e.action !== filter) return false;
      if (search && !e.session_id.toLowerCase().includes(search.toLowerCase())) return false;
      return true;
    });
  }, [entries, filter, search]);

  return (
    <div className="flex-1 p-8 overflow-auto">
      <div className="flex items-center justify-between mb-4">
        <h1 className="text-lg font-semibold">Session history</h1>
        {valid !== null && (
          <span
            className={`text-xs px-3 py-1 rounded-full border ${
              valid ? "border-success text-success" : "border-error text-error"
            }`}
          >
            Audit chain: {valid ? "verified" : "TAMPERED"}
          </span>
        )}
      </div>

      <div className="flex items-center gap-3 mb-4">
        <input
          placeholder="Search by session ID…"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="flex-1 bg-surface-container border border-outline-variant rounded px-3 py-1.5 text-xs"
        />
        <select
          value={filter}
          onChange={(e) => setFilter(e.target.value)}
          className="bg-surface-container border border-outline-variant rounded px-3 py-1.5 text-xs"
        >
          <option value="all">All decisions</option>
          <option value="allow">ALLOW</option>
          <option value="escalate">ESCALATE</option>
          <option value="reject">REJECT</option>
        </select>
      </div>

      <table className="w-full text-sm">
        <thead className="text-on-surface-muted text-xs uppercase">
          <tr className="text-left">
            <th className="pb-2">#</th>
            <th className="pb-2">Session</th>
            <th className="pb-2">Decision</th>
            <th className="pb-2">Reason codes</th>
            <th className="pb-2">Entry hash</th>
          </tr>
        </thead>
        <tbody>
          {filtered.map((e) => (
            <tr key={e.index} className="border-t border-outline-variant/40">
              <td className="py-2 font-mono text-xs">{e.index}</td>
              <td className="py-2 font-mono text-xs">{e.session_id.slice(0, 8)}</td>
              <td className="py-2 uppercase text-xs">{e.action}</td>
              <td className="py-2 text-xs text-on-surface-variant">{e.reason_codes.join(", ") || "—"}</td>
              <td className="py-2 font-mono text-xs text-on-surface-muted">{e.entry_hash.slice(0, 10)}…</td>
            </tr>
          ))}
          {filtered.length === 0 && (
            <tr>
              <td colSpan={5} className="py-6 text-center text-xs text-on-surface-muted">
                No sessions match this filter.
              </td>
            </tr>
          )}
        </tbody>
      </table>
    </div>
  );
}

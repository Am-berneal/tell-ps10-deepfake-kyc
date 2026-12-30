import { NavLink } from "react-router-dom";
import { motion } from "framer-motion";

function NavItem({ to, icon, label }) {
  return (
    <NavLink
      to={to}
      className={({ isActive }) =>
        `flex items-center gap-gutter-md px-gutter-md py-gutter-sm rounded font-label text-[13px] font-medium transition-colors duration-150 ${
          isActive
            ? "bg-primary-container text-primary border border-primary/30"
            : "text-on-surface-variant hover:bg-surface-container-high hover:text-on-surface border border-transparent"
        }`
      }
    >
      <span className="material-symbols-outlined text-[18px]">{icon}</span>
      <span>{label}</span>
    </NavLink>
  );
}

export default function AppShell({ sessionId, children }) {
  return (
    <div className="h-screen w-full flex flex-col bg-surface text-on-surface overflow-hidden">
      {/* Window chrome */}
      <header className="h-10 w-full bg-surface-container border-b border-outline-variant px-4 flex items-center justify-between shrink-0 select-none">
        <div className="flex items-center gap-2">
          <motion.span
            className="w-2 h-2 rounded-full bg-primary"
            animate={{ opacity: [0.5, 1, 0.5] }}
            transition={{ duration: 2, repeat: Infinity, ease: "easeInOut" }}
          />
          <span className="text-xs text-on-surface-variant">Tell — Live Session</span>
        </div>
        <div className="flex items-center gap-1">
          {["minimize", "crop_square", "close"].map((icon) => (
            <button
              key={icon}
              className="inline-flex items-center justify-center w-8 h-8 rounded-sm text-on-surface-variant hover:bg-surface-container-high hover:text-on-surface transition-colors duration-150"
            >
              <span className="material-symbols-outlined text-[16px]">{icon}</span>
            </button>
          ))}
        </div>
      </header>

      <div className="flex-1 flex min-h-0">
        <aside className="w-[240px] shrink-0 bg-surface-container border-r border-outline-variant flex flex-col justify-between p-4">
          <div className="flex flex-col gap-8">
            <div className="flex items-center gap-3 px-2 pt-1">
              <div className="w-8 h-8 rounded bg-primary-container border border-primary/40 flex items-center justify-center">
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none">
                  <path
                    d="M12 3L4 6.5V12C4 16.97 7.41 21.56 12 22.8C16.59 21.56 20 16.97 20 12V6.5L12 3Z"
                    stroke="#38E8E0"
                    strokeWidth="1.8"
                    strokeLinejoin="round"
                  />
                  <circle cx="12" cy="12" r="2.75" fill="#38E8E0" />
                </svg>
              </div>
              <span className="font-semibold text-lg">Tell</span>
            </div>
            <nav className="flex flex-col gap-1">
              <NavItem to="/" icon="videocam" label="Live Session" />
              <NavItem to="/history" icon="history" label="History" />
              <NavItem to="/settings" icon="settings" label="Settings" />
            </nav>
          </div>

          <div className="pt-4 border-t border-outline-variant">
            <div className="w-full inline-flex items-center justify-center gap-2 px-3 py-2 rounded-full bg-surface-container-high border border-outline-variant text-on-surface-variant">
              <span className="font-mono text-xs tabular-nums">
                {sessionId ? `Session #${sessionId.slice(0, 8)}` : "No active session"}
              </span>
            </div>
          </div>
        </aside>

        <main className="flex-1 min-w-0 flex flex-col">{children}</main>
      </div>
    </div>
  );
}

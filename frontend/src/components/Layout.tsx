import { NavLink } from "react-router-dom";
import type { PropsWithChildren } from "react";

const links = [
  { to: "/", label: "Dashboard" },
  { to: "/logs", label: "Logs" },
  { to: "/alerts", label: "Alerts" },
  { to: "/ai-missed-attacks", label: "Detection Gaps" },
  { to: "/timeline", label: "Timeline" },
  { to: "/model-summary", label: "Model Summary" },
  { to: "/sample-data", label: "Sample Data" }
];

export function Layout({ children }: PropsWithChildren) {
  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div>
          <h1>SOC Log Analysis</h1>
          <p className="muted">University SOC lab</p>
        </div>
        <nav className="nav-list">
          {links.map((link) => (
            <NavLink
              className={({ isActive }) => (isActive ? "nav-link active" : "nav-link")}
              key={link.to}
              to={link.to}
            >
              {link.label}
            </NavLink>
          ))}
        </nav>
      </aside>
      <main className="content">{children}</main>
    </div>
  );
}

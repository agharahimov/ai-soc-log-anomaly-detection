import { NavLink } from "react-router-dom";
import type { PropsWithChildren } from "react";

const links = [
  { to: "/", label: "Dashboard" },
  { to: "/logs", label: "Logs" },
  { to: "/alerts", label: "Alerts" },
  { to: "/ai-missed-attacks", label: "AI Missed Attacks" },
  { to: "/timeline", label: "Timeline" },
  { to: "/model-summary", label: "Model Summary" },
  { to: "/sample-data", label: "Sample Data" }
];

export function Layout({ children }: PropsWithChildren) {
  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div>
          <p className="eyebrow">University SOC Lab</p>
          <h1>SOC Log Analysis MVP</h1>
          <p className="muted">
            AI assists triage. Analysts still validate integrity, context, and blind spots.
          </p>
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

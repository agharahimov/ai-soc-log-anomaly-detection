import { FormEvent, useEffect, useState } from "react";
import { api } from "../api/client";
import { AlertTable } from "../components/AlertTable";
import type { Alert } from "../types";

const initialFilters = { alert_type: "", severity: "", status: "", host: "", user: "", event_type: "" };

export function AlertsPage() {
  const [alerts, setAlerts] = useState<Alert[] | null>(null);
  const [filters, setFilters] = useState(initialFilters);
  const [query, setQuery] = useState("");
  const [model, setModel] = useState("isolation_forest");
  const [mode, setMode] = useState("both");
  const [busy, setBusy] = useState(false);
  const [runMessage, setRunMessage] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    api.alerts<Alert[]>(query).then((value) => {
      if (active) setAlerts(value);
    }).catch((err) => {
      if (active) setError(err.message);
    });
    return () => { active = false; };
  }, [query]);

  const runDetection = async () => {
    setBusy(true);
    setRunMessage("");
    setError("");
    try {
      const result = await api.runDetection(model, mode);
      setRunMessage(`${result.message} · ${result.ai_alerts_created} new ML alerts · ${result.rule_alerts_created} new rule alerts`);
      setAlerts(await api.alerts<Alert[]>(query));
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  };

  const applyFilters = (event: FormEvent) => {
    event.preventDefault();
    const search = new URLSearchParams(Object.entries(filters).flatMap(([key, value]) => value.trim() ? [[key, value.trim()]] : []));
    setError("");
    setQuery(`?${search}`);
  };

  return (
    <div className="page-grid">
      <section className="card">
        <h2>Alerts and Triage</h2>
        <div className="control-grid">
          <label>Detection mode<select value={mode} onChange={(event) => setMode(event.target.value)}>
            <option value="both">Rules and ML</option>
            <option value="rules">Rules only</option>
            <option value="ml">ML only</option>
          </select></label>
          <label>Model<select value={model} disabled={mode === "rules"} onChange={(event) => setModel(event.target.value)}>
            <option value="isolation_forest">Isolation Forest</option>
            <option value="lof">Local Outlier Factor</option>
          </select></label>
          <button onClick={runDetection} disabled={busy}>{busy ? "Running…" : "Run Detection"}</button>
        </div>
        {runMessage && <p role="status">{runMessage}</p>}
      </section>

      <section className="card">
        <form className="control-grid" onSubmit={applyFilters}>
          <label>Alert type<select value={filters.alert_type} onChange={(event) => setFilters({ ...filters, alert_type: event.target.value })}>
            <option value="">All types</option><option value="rule">Rule</option><option value="ai">ML</option>
          </select></label>
          <label>Severity<select value={filters.severity} onChange={(event) => setFilters({ ...filters, severity: event.target.value })}>
            {["", "low", "medium", "high", "critical"].map((item) => <option value={item} key={item}>{item || "All severities"}</option>)}
          </select></label>
          <label>Status<select value={filters.status} onChange={(event) => setFilters({ ...filters, status: event.target.value })}>
            {["", "new", "investigating", "closed", "false_positive"].map((item) => <option value={item} key={item}>{item.replaceAll("_", " ") || "All statuses"}</option>)}
          </select></label>
          <label>Host<input value={filters.host} onChange={(event) => setFilters({ ...filters, host: event.target.value })} /></label>
          <label>User<input value={filters.user} onChange={(event) => setFilters({ ...filters, user: event.target.value })} /></label>
          <label>Event type<input value={filters.event_type} onChange={(event) => setFilters({ ...filters, event_type: event.target.value })} /></label>
          <button type="submit" disabled={busy}>Apply Filters</button>
        </form>
      </section>

      {error && <p role="alert">{error}</p>}
      {alerts ? <AlertTable alerts={alerts} /> : !error && <p role="status">Loading alerts…</p>}
    </div>
  );
}

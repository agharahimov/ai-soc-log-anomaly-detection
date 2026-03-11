import { FormEvent, useEffect, useState } from "react";
import { api } from "../api/client";
import { AlertTable } from "../components/AlertTable";
import type { Alert } from "../types";

export function AlertsPage() {
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [filters, setFilters] = useState({ severity: "", status: "", host: "", user: "", event_type: "" });
  const [runMessage, setRunMessage] = useState("");

  const refresh = (query = "") => api.alerts<Alert[]>(query).then(setAlerts).catch(console.error);

  useEffect(() => {
    refresh();
  }, []);

  const runDetection = async () => {
    const result = (await api.runDetection({
      model_type: "isolation_forest",
      contamination: 0.12,
      threshold: 0.55,
      min_events: 10
    })) as { ai_alerts_created: number; rule_alerts_created: number };
    setRunMessage(
      `Detection completed. AI alerts: ${result.ai_alerts_created}, rule alerts: ${result.rule_alerts_created}`
    );
    refresh();
  };

  const applyFilters = (event: FormEvent) => {
    event.preventDefault();
    const search = new URLSearchParams(
      Object.entries(filters).filter(([, value]) => value.trim() !== "")
    ).toString();
    refresh(search ? `?${search}` : "");
  };

  return (
    <div className="page-grid">
      <section className="card">
        <div className="row-between">
          <div>
            <h2>Alerts and Triage</h2>
            <p className="muted">AI and rule detections appear together so analysts can compare coverage.</p>
          </div>
          <button onClick={runDetection}>Run Detection</button>
        </div>
        {runMessage ? <p className="muted">{runMessage}</p> : null}
      </section>

      <section className="card">
        <form className="form-grid" onSubmit={applyFilters}>
          <input placeholder="Severity" value={filters.severity} onChange={(event) => setFilters({ ...filters, severity: event.target.value })} />
          <input placeholder="Status" value={filters.status} onChange={(event) => setFilters({ ...filters, status: event.target.value })} />
          <input placeholder="Host" value={filters.host} onChange={(event) => setFilters({ ...filters, host: event.target.value })} />
          <input placeholder="User" value={filters.user} onChange={(event) => setFilters({ ...filters, user: event.target.value })} />
          <input placeholder="Event type" value={filters.event_type} onChange={(event) => setFilters({ ...filters, event_type: event.target.value })} />
          <button type="submit">Apply Filters</button>
        </form>
      </section>

      <AlertTable alerts={alerts} />
    </div>
  );
}

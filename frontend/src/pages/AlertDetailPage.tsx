import { FormEvent, useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { api } from "../api/client";
import type { Alert } from "../types";

export function AlertDetailPage() {
  const { alertId = "" } = useParams();
  const [alert, setAlert] = useState<Alert | null>(null);
  const [status, setStatus] = useState("investigating");
  const [notes, setNotes] = useState("");
  const [analystNote, setAnalystNote] = useState("");

  const refresh = () => api.alert<Alert>(alertId).then(setAlert).catch(console.error);

  useEffect(() => {
    refresh();
  }, [alertId]);

  const handleUpdate = async (event: FormEvent) => {
    event.preventDefault();
    await api.updateAlert(alertId, { status, notes, analyst_note: analystNote });
    setAnalystNote("");
    refresh();
  };

  if (!alert) {
    return <p>Loading alert...</p>;
  }

  return (
    <div className="page-grid">
      <section className="card">
        <h2>{alert.title}</h2>
        <p>{alert.reason}</p>
        <ul className="inline-list">
          <li>Severity: {alert.severity}</li>
          <li>Status: {alert.status}</li>
          <li>Type: {alert.alert_type}</li>
          <li>Score: {alert.anomaly_score?.toFixed(3) ?? "n/a"}</li>
        </ul>
      </section>

      <section className="card">
        <h3>Alert Context</h3>
        <p>{alert.explanation}</p>
        <pre>{alert.event.raw_log}</pre>
      </section>

      <section className="card">
        <h3>Update Status</h3>
        <form className="form-grid" onSubmit={handleUpdate}>
          <select value={status} onChange={(event) => setStatus(event.target.value)}>
            <option value="new">new</option>
            <option value="investigating">investigating</option>
            <option value="closed">closed</option>
            <option value="false_positive">false_positive</option>
          </select>
          <textarea placeholder="Case notes" value={notes} onChange={(event) => setNotes(event.target.value)} rows={4} />
          <textarea placeholder="Add analyst note entry" value={analystNote} onChange={(event) => setAnalystNote(event.target.value)} rows={3} />
          <button type="submit">Save</button>
        </form>
      </section>

      <section className="card">
        <h3>Neighboring Events</h3>
        <div className="timeline-list">
          {alert.neighboring_events?.map((item) => (
            <article key={item.id} className="timeline-item">
              <strong>{item.timestamp}</strong>
              <span>{item.event_type}</span>
              <p>{item.message}</p>
            </article>
          ))}
        </div>
      </section>
    </div>
  );
}

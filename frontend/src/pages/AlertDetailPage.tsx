import { FormEvent, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api } from "../api/client";
import type { Alert } from "../types";

export function AlertDetailPage() {
  const { alertId = "" } = useParams();
  return <AlertDetail key={alertId} alertId={alertId} />;
}

function AlertDetail({ alertId }: { alertId: string }) {
  const [alert, setAlert] = useState<Alert | null>(null);
  const [status, setStatus] = useState("new");
  const [notes, setNotes] = useState("");
  const [analystNote, setAnalystNote] = useState("");
  const [error, setError] = useState("");
  const [saved, setSaved] = useState(false);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api.alert<Alert>(alertId).then((value) => {
      setAlert(value);
      setStatus(value.status);
      setNotes(value.notes ?? "");
    }).catch((err) => setError(err.message));
  }, [alertId]);

  const handleUpdate = async (event: FormEvent) => {
    event.preventDefault();
    setBusy(true);
    setError("");
    setSaved(false);
    try {
      await api.updateAlert(alertId, { status, notes, analyst_note: analystNote });
      setAnalystNote("");
      setAlert(await api.alert<Alert>(alertId));
      setSaved(true);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  };

  if (!alert) return error ? <p role="alert">{error}</p> : <p role="status">Loading alert…</p>;

  return (
    <div className="page-grid">
      <section className="card">
        <h2>{alert.title}</h2>
        <p>{alert.reason}</p>
        <ul className="inline-list">
          <li>Severity: {alert.severity}</li>
          <li>Status: {alert.status.replaceAll("_", " ")}</li>
          <li>Type: {alert.alert_type === "ai" ? "ML" : "Rule"}</li>
          {alert.anomaly_score !== null && <li>Relative score: {alert.anomaly_score.toFixed(3)}</li>}
        </ul>
        <Link to={`/timeline?alert=${alert.id}`}>Investigate timeline</Link>
      </section>

      <section className="card">
        <h3>Alert Context</h3>
        {alert.explanation !== alert.reason && <p>{alert.explanation}</p>}
        <pre>{alert.event.raw_log}</pre>
      </section>

      <section className="card">
        <h3>Analyst Triage</h3>
        <form className="form-grid" onSubmit={handleUpdate}>
          <label>Status<select value={status} onChange={(event) => setStatus(event.target.value)}>
            <option value="new">New</option>
            <option value="investigating">Investigating</option>
            <option value="closed">Closed</option>
            <option value="false_positive">False positive</option>
          </select></label>
          <label>Case notes<textarea value={notes} onChange={(event) => setNotes(event.target.value)} rows={2} maxLength={4000} /></label>
          <label>Add analyst note<textarea value={analystNote} onChange={(event) => setAnalystNote(event.target.value)} rows={2} maxLength={4000} /></label>
          <button type="submit" disabled={busy}>Save</button>
        </form>
        {saved && <p role="status">Alert updated.</p>}
        {error && <p role="alert">{error}</p>}
        {(alert.analyst_notes ?? []).map((note) => (
          <article className="timeline-item" key={note.id}>
            <small>{note.created_at.replace("T", " ")} UTC</small>
            <p>{note.note}</p>
          </article>
        ))}
      </section>

      <section className="card">
        <h3>Related Events Within 30 Minutes</h3>
        <div className="timeline-list">
          {alert.neighboring_events?.map((item) => (
            <article key={item.id} className="timeline-item">
              <strong>{item.timestamp ? item.timestamp.replace("T", " ") + " UTC" : "Missing timestamp"}</strong>
              <span>{item.event_type}</span>
              <p>{item.message}</p>
            </article>
          ))}
        </div>
      </section>
    </div>
  );
}

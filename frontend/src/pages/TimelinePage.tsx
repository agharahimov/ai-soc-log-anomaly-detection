import { FormEvent, useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { api } from "../api/client";

type TimelineResponse = {
  alert_id: number;
  center_event_id: number;
  window_minutes: number;
  entities: {
    user: string | null;
    hostname: string | null;
    ip_address: string | null;
  };
  events: Array<{
    id: number;
    timestamp: string | null;
    event_type: string;
    severity: string;
    message: string;
    user: string | null;
    hostname: string | null;
    ip_address: string | null;
    raw_log: string;
  }>;
};

export function TimelinePage() {
  const [params, setParams] = useSearchParams();
  const requestedAlert = params.get("alert");
  const requestedWindow = Number(params.get("window") ?? "120");
  const [alertId, setAlertId] = useState(requestedAlert ?? "");
  const [windowMinutes, setWindowMinutes] = useState(requestedWindow);
  const [timeline, setTimeline] = useState<TimelineResponse | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!requestedAlert) return;
    let active = true;
    setError("");
    setLoading(true);
    setTimeline(null);
    api.timeline<TimelineResponse>(requestedAlert, requestedWindow).then((value) => {
      if (active) setTimeline(value);
    }).catch((err) => {
      if (active) setError(err.message);
    }).finally(() => {
      if (active) setLoading(false);
    });
    return () => { active = false; };
  }, [requestedAlert, requestedWindow]);

  const fetchTimeline = (event: FormEvent) => {
    event.preventDefault();
    setParams({ alert: alertId, window: String(windowMinutes) });
  };

  return (
    <div className="page-grid">
      <section className="card">
        <h2>Timeline Investigation</h2>
        <form className="form-grid" onSubmit={fetchTimeline}>
          <input aria-label="Alert ID" type="number" min="1" required value={alertId} onChange={(event) => setAlertId(event.target.value)} />
          <select aria-label="Time window" value={windowMinutes} onChange={(event) => setWindowMinutes(Number(event.target.value))}>
            <option value={30}>+/- 30 minutes</option>
            <option value={120}>+/- 2 hours</option>
            <option value={1440}>+/- 24 hours</option>
          </select>
          <button type="submit">Load Timeline</button>
        </form>
      </section>

      {error && <p role="alert">{error}</p>}
      {loading && <p role="status">Loading timeline…</p>}
      {timeline ? (
        <section className="card">
          <h3>Related Activity</h3>
          <p>
            User: {timeline.entities.user ?? "n/a"} | Host: {timeline.entities.hostname ?? "n/a"} | IP:{" "}
            {timeline.entities.ip_address ?? "n/a"}
          </p>
          <div className="timeline-list">
            {timeline.events.map((item) => (
              <article key={item.id} className="timeline-item">
                <strong>{item.timestamp ? item.timestamp.replace("T", " ") + " UTC" : "Missing timestamp"}</strong>
                {item.id === timeline.center_event_id && <small>Alert event</small>}
                <span>
                  {item.event_type} ({item.severity})
                </span>
                <p>{item.message}</p>
                <small>
                  {item.user ?? "n/a"} | {item.hostname ?? "n/a"} | {item.ip_address ?? "n/a"}
                </small>
              </article>
            ))}
          </div>
        </section>
      ) : null}
    </div>
  );
}

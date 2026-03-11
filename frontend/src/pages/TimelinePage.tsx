import { FormEvent, useState } from "react";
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
    timestamp: string;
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
  const [alertId, setAlertId] = useState("");
  const [windowMinutes, setWindowMinutes] = useState(120);
  const [timeline, setTimeline] = useState<TimelineResponse | null>(null);

  const fetchTimeline = async (event: FormEvent) => {
    event.preventDefault();
    if (!alertId) return;
    const result = await api.timeline<TimelineResponse>(alertId, windowMinutes);
    setTimeline(result);
  };

  return (
    <div className="page-grid">
      <section className="card">
        <h2>Timeline Investigation</h2>
        <form className="form-grid" onSubmit={fetchTimeline}>
          <input placeholder="Alert ID" value={alertId} onChange={(event) => setAlertId(event.target.value)} />
          <select value={windowMinutes} onChange={(event) => setWindowMinutes(Number(event.target.value))}>
            <option value={30}>+/- 30 minutes</option>
            <option value={120}>+/- 2 hours</option>
            <option value={1440}>+/- 24 hours</option>
          </select>
          <button type="submit">Load Timeline</button>
        </form>
      </section>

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
                <strong>{item.timestamp}</strong>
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

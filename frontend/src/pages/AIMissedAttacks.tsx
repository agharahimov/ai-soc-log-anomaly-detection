import { useEffect, useState } from "react";
import { api } from "../api/client";
import type { MissedAttack } from "../types";

type ResponsePayload = {
  explanation: string;
  model_run_id: number | null;
  unscored_rule_events: number | null;
  results: MissedAttack[];
};

export function AIMissedAttacksPage() {
  const [data, setData] = useState<ResponsePayload | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api.missedAttacks<ResponsePayload>().then(setData).catch((err) => setError(err.message));
  }, []);

  if (error) return <p role="alert">{error}</p>;
  if (!data) return <p role="status">Loading detection gaps…</p>;

  return (
    <div className="page-grid">
      <section className="card">
        <h2>Detection Gaps</h2>
        <p>{data.explanation}</p>
        {data.model_run_id !== null && (
          <p className="muted">Run #{data.model_run_id} · {data.results.length} rule-only events · {data.unscored_rule_events} rule-matched events outside this run</p>
        )}
      </section>

      {data.results.length > 0 && (
        <section className="card table-card">
          <table>
            <thead>
              <tr><th>Time (UTC)</th><th>Entity</th><th>Event</th><th>Relative ML score</th><th>Rule observations</th></tr>
            </thead>
            <tbody>
              {data.results.map((item) => (
                <tr key={item.event_id}>
                  <td>{item.timestamp ? item.timestamp.replace("T", " ") : "Missing"}</td>
                  <td>{[item.user, item.host, item.ip].filter(Boolean).join(" · ") || "—"}</td>
                  <td>{item.event_type}</td>
                  <td>{item.ai_score.toFixed(3)}</td>
                  <td>{item.rules.map((rule) => (
                    <div key={rule.name}>
                      <strong>{rule.name}</strong> · {rule.status.replaceAll("_", " ")}
                      <div className="muted">{rule.reason}</div>
                    </div>
                  ))}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      )}
    </div>
  );
}

import { useEffect, useState } from "react";
import { api } from "../api/client";
import type { MissedAttack } from "../types";

type ResponsePayload = {
  explanation: string;
  results: MissedAttack[];
};

export function AIMissedAttacksPage() {
  const [data, setData] = useState<ResponsePayload | null>(null);

  useEffect(() => {
    api.missedAttacks<ResponsePayload>().then(setData).catch(console.error);
  }, []);

  if (!data) {
    return <p>Loading missed attacks...</p>;
  }

  return (
    <div className="page-grid">
      <section className="card">
        <p className="eyebrow">AI Detection Gaps</p>
        <h2>AI Missed Attacks</h2>
        <p>
          This panel shows suspicious activities that match rule-based security patterns but were NOT
          detected by the anomaly detection model. This demonstrates the limitations of AI-based
          detection systems.
        </p>
        <p className="muted">{data.explanation}</p>
      </section>

      <section className="card table-card">
        <table>
          <thead>
            <tr>
              <th>Timestamp</th>
              <th>User</th>
              <th>Host</th>
              <th>IP</th>
              <th>Event type</th>
              <th>AI score</th>
              <th>Reason AI missed it</th>
              <th>Rule triggered</th>
            </tr>
          </thead>
          <tbody>
            {data.results.map((item, index) => (
              <tr key={`${item.timestamp}-${item.user}-${index}`} className={`risk-${item.risk_level}`}>
                <td>{item.timestamp ?? "n/a"}</td>
                <td>{item.user ?? "n/a"}</td>
                <td>{item.host ?? "n/a"}</td>
                <td>{item.ip ?? "n/a"}</td>
                <td>{item.event_type}</td>
                <td>{item.ai_score ?? "n/a"}</td>
                <td>{item.reason}</td>
                <td>{item.rule_trigger}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </div>
  );
}

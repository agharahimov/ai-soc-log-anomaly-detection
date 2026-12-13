import { Link } from "react-router-dom";
import type { Alert } from "../types";

type AlertTableProps = {
  alerts: Alert[];
};

export function AlertTable({ alerts }: AlertTableProps) {
  if (!alerts.length) return <p>No alerts match the current filters.</p>;
  return (
    <div className="card table-card">
      <table>
        <thead>
          <tr>
            <th>ID</th>
            <th>Type</th>
            <th>Severity</th>
            <th>Status</th>
            <th>Entity</th>
            <th>Observation</th>
            <th>Relative score</th>
          </tr>
        </thead>
        <tbody>
          {alerts.map((alert) => (
            <tr key={alert.id}>
              <td>
                <Link to={`/alerts/${alert.id}`}>#{alert.id}</Link>
              </td>
              <td>{alert.alert_type === "ai" ? "ML" : "Rule"}</td>
              <td>{alert.severity}</td>
              <td>{alert.status.replaceAll("_", " ")}</td>
              <td>{alert.related_user || alert.related_host || alert.related_ip || "n/a"}</td>
              <td>{alert.reason}</td>
              <td>{alert.anomaly_score?.toFixed(3) ?? "—"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

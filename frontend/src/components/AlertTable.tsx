import { Link } from "react-router-dom";
import type { Alert } from "../types";

type AlertTableProps = {
  alerts: Alert[];
};

export function AlertTable({ alerts }: AlertTableProps) {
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
            <th>Reason</th>
          </tr>
        </thead>
        <tbody>
          {alerts.map((alert) => (
            <tr key={alert.id}>
              <td>
                <Link to={`/alerts/${alert.id}`}>#{alert.id}</Link>
              </td>
              <td>{alert.alert_type}</td>
              <td>{alert.severity}</td>
              <td>{alert.status}</td>
              <td>{alert.related_user || alert.related_host || alert.related_ip || "n/a"}</td>
              <td>{alert.reason}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

import { FormEvent, useEffect, useState } from "react";
import { api } from "../api/client";
import type { LogEvent } from "../types";

export function LogsPage() {
  const [logs, setLogs] = useState<LogEvent[]>([]);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [parserName, setParserName] = useState("auto");
  const [uploadMessage, setUploadMessage] = useState("");

  const refresh = () => api.logs<LogEvent[]>().then(setLogs).catch(console.error);

  useEffect(() => {
    refresh();
  }, []);

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();
    if (!selectedFile) return;
    const result = await api.uploadLogs(selectedFile, parserName);
    setUploadMessage(`Uploaded ${result.filename} with checksum ${result.checksum.slice(0, 12)}...`);
    setSelectedFile(null);
    refresh();
  };

  return (
    <div className="page-grid">
      <section className="card">
        <h2>Log Ingestion</h2>
        <form className="form-grid" onSubmit={handleSubmit}>
          <input type="file" accept=".csv,.jsonl,.log,.txt" onChange={(event) => setSelectedFile(event.target.files?.[0] ?? null)} />
          <select value={parserName} onChange={(event) => setParserName(event.target.value)}>
            <option value="auto">Auto parser</option>
            <option value="auth">Auth parser</option>
            <option value="web">Web parser</option>
            <option value="app">Application parser</option>
          </select>
          <button type="submit">Upload</button>
        </form>
        {uploadMessage ? <p className="muted">{uploadMessage}</p> : null}
      </section>

      <section className="card table-card">
        <h2>Normalized Events</h2>
        <table>
          <thead>
            <tr>
              <th>Time</th>
              <th>Host</th>
              <th>User</th>
              <th>IP</th>
              <th>Type</th>
              <th>Severity</th>
              <th>Message</th>
            </tr>
          </thead>
          <tbody>
            {logs.map((log) => (
              <tr key={log.id}>
                <td>{log.timestamp ?? "missing"}</td>
                <td>{log.hostname ?? "n/a"}</td>
                <td>{log.user ?? "n/a"}</td>
                <td>{log.ip_address ?? "n/a"}</td>
                <td>{log.event_type}</td>
                <td>{log.severity}</td>
                <td>{log.message}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </div>
  );
}

import { FormEvent, useEffect, useState } from "react";
import { api } from "../api/client";
import type { LogEvent, LogFile } from "../types";

export function LogsPage() {
  const [data, setData] = useState<{ logs: LogEvent[]; files: LogFile[] } | null>(null);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [parserName, setParserName] = useState("auto");
  const [uploadMessage, setUploadMessage] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const refresh = async () => {
    const [logs, files] = await Promise.all([api.logs<LogEvent[]>(), api.logFiles<LogFile[]>()]);
    setData({ logs, files });
  };

  useEffect(() => {
    refresh().catch((err) => setError(err.message));
  }, []);

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!selectedFile) return;
    const input = event.currentTarget.elements.namedItem("log-file") as HTMLInputElement;
    setError("");
    setBusy(true);
    setUploadMessage("");
    try {
      const result = await api.uploadLogs(selectedFile, parserName);
      setUploadMessage(`${result.duplicate ? "Already imported" : "Imported"} ${result.filename} · ${result.parsed_events} events`);
      setSelectedFile(null);
      input.value = "";
      await refresh();
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="page-grid">
      <section className="card">
        <h2>Log Ingestion</h2>
        <p className="muted">UTF-8 CSV, JSONL, NDJSON or key=value text · 2 MiB maximum</p>
        <form className="control-grid" onSubmit={handleSubmit}>
          <label>Log file<input name="log-file" type="file" accept=".csv,.jsonl,.ndjson,.log,.txt" disabled={busy} onChange={(event) => setSelectedFile(event.target.files?.[0] ?? null)} /></label>
          <label>Parser<select value={parserName} onChange={(event) => setParserName(event.target.value)}>
            <option value="auto">Auto parser</option>
            <option value="auth">Auth parser</option>
            <option value="web">Web parser</option>
            <option value="app">Application parser</option>
          </select></label>
          <button type="submit" disabled={!selectedFile || busy}>{busy ? "Uploading…" : "Upload"}</button>
        </form>
        {uploadMessage && <p role="status">{uploadMessage}</p>}
        {error && <p role="alert">{error}</p>}
      </section>
      {!data && !error && <p role="status">Loading logs…</p>}

      <section className="card table-card">
        <h2>Normalized Events</h2>
        {data?.logs.length ? (
          <table>
            <thead>
              <tr><th>Time (UTC)</th><th>Host / User</th><th>IP</th><th>Type</th><th>Severity</th><th>Message / Raw Record</th></tr>
            </thead>
            <tbody>
              {data.logs.map((log) => (
                <tr key={log.id}>
                  <td>{log.timestamp?.replace("T", " ") ?? "—"}{log.timestamp_issue && (
                    <small className="integrity-issue">{log.timestamp_issue.replaceAll("_", " ")}</small>
                  )}</td>
                  <td>{log.hostname ?? "—"}<div className="muted">{log.user ?? "—"}</div></td>
                  <td>{log.ip_address ?? "—"}</td>
                  <td>{log.event_type}</td>
                  <td>{log.severity}</td>
                  <td>
                    {log.message}
                    {log.ingest_error && <small className="integrity-issue">{log.ingest_error}</small>}
                    <details><summary>Raw record</summary><pre>{log.raw_log}</pre></details>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : data && <p>No events yet. Upload a file or load a bundled sample.</p>}
        {data?.logs.length === 500 && <p className="muted">Showing the latest 500 records.</p>}
      </section>

      {!!data?.files.length && <section className="card table-card">
        <h2>File Integrity</h2>
        <table>
          <thead><tr><th>File</th><th>SHA-256</th><th>Records</th><th>Malformed</th><th>Changed checksum</th></tr></thead>
          <tbody>{data.files.map((file) => (
            <tr key={file.id}>
              <td>{file.filename}</td><td><code>{file.checksum}</code></td>
              <td>{file.ingestion_metadata.parsed_rows}</td><td>{file.ingestion_metadata.malformed_rows}</td>
              <td>{file.changed_from_previous ? "Yes" : "—"}</td>
            </tr>
          ))}</tbody>
        </table>
      </section>}
    </div>
  );
}

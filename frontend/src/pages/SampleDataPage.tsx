import { useEffect, useState } from "react";
import { api } from "../api/client";
import type { DatasetInfo } from "../types";

export function SampleDataPage() {
  const [datasets, setDatasets] = useState<DatasetInfo[] | null>(null);
  const [message, setMessage] = useState("");

  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api.datasets<{ datasets: DatasetInfo[] }>().then((data) => setDatasets(data.datasets)).catch((err) => setError(err.message));
  }, []);

  const loadDataset = async (name: string) => {
    setBusy(true);
    setError("");
    setMessage("");
    try {
      const result = await api.loadDataset(name);
      setMessage(`${result.duplicate ? "Already loaded" : "Loaded"} ${result.filename} · ${result.parsed_events} events`);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="page-grid">
      <section className="card">
        <h2>Sample Data</h2>
        <p>
          Use the bundled datasets to demonstrate brute force noise, benign bursts, low-and-slow evasion,
          suspicious login pivots, and simplified lateral movement.
        </p>
        {message ? <p role="status">{message}</p> : null}
      </section>

      {error && <p role="alert">{error}</p>}
      {!datasets && !error && <p role="status">Loading datasets…</p>}
      {datasets?.length === 0 && <p>No bundled datasets were found.</p>}
      {datasets && datasets.length > 0 && <section className="card table-card">
        <table>
          <thead>
            <tr>
              <th>Dataset</th>
              <th>Format</th>
              <th>Action</th>
            </tr>
          </thead>
          <tbody>
            {datasets.map((dataset) => (
              <tr key={dataset.name}>
                <td>{dataset.name}</td>
                <td>{dataset.format}</td>
                <td>
                  <button disabled={busy} onClick={() => loadDataset(dataset.name)}>Load</button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>}
    </div>
  );
}

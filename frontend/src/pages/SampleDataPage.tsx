import { useEffect, useState } from "react";
import { api } from "../api/client";
import type { DatasetInfo } from "../types";

export function SampleDataPage() {
  const [datasets, setDatasets] = useState<DatasetInfo[]>([]);
  const [message, setMessage] = useState("");

  useEffect(() => {
    api.datasets<{ datasets: DatasetInfo[] }>().then((data) => setDatasets(data.datasets)).catch(console.error);
  }, []);

  const loadDataset = async (name: string) => {
    const result = (await api.loadDataset(name)) as { filename: string; parsed_events: number };
    setMessage(`Loaded ${result.filename}. Parsed events: ${result.parsed_events}.`);
  };

  return (
    <div className="page-grid">
      <section className="card">
        <h2>Demo Loader</h2>
        <p>
          Use the bundled datasets to demonstrate brute force noise, benign bursts, low-and-slow evasion,
          suspicious login pivots, and simplified lateral movement.
        </p>
        {message ? <p className="muted">{message}</p> : null}
      </section>

      <section className="card table-card">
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
                  <button onClick={() => loadDataset(dataset.name)}>Load</button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </div>
  );
}

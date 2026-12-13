import { useEffect, useState } from "react";
import { api } from "../api/client";
import type { DetectionSummary } from "../types";

export function ModelSummaryPage() {
  const [summary, setSummary] = useState<DetectionSummary | null>(null);

  const [error, setError] = useState("");

  useEffect(() => {
    api.detectionSummary<DetectionSummary>().then(setSummary).catch((err) => setError(err.message));
  }, []);

  if (error) return <p role="alert">{error}</p>;
  if (!summary) {
    return <p>Loading model summary...</p>;
  }

  return (
    <div className="page-grid">
      <section className="card">
        <h2>Detection Summary</h2>
        <p>{summary.comparison.message}</p>
        <ul className="inline-list">
          <li>ML alerts: {summary.comparison.ai_alerts}</li>
          <li>Rule alerts: {summary.comparison.rule_alerts}</li>
        </ul>
      </section>

      {!summary.runs.length && <p>Run Isolation Forest or Local Outlier Factor to see model results.</p>}
      {summary.runs.map((run) => (
        <section className="card" key={run.id}>
          <h3>
            Run #{run.id}: {run.model_type === "lof" ? "Local Outlier Factor" : "Isolation Forest"}
          </h3>
          <p>{run.legacy ? "Historical run from the earlier scoring implementation." : run.notes}</p>
          <ul className="inline-list">
            <li>Threshold: {run.threshold}</li>
            <li>Contamination: {run.contamination}</li>
            <li>Features: {run.feature_summary.feature_count}</li>
            <li>Events scored: {run.metrics.event_count}</li>
            <li>Flagged events: {run.metrics.flagged_events ?? "Unavailable"}</li>
            <li>Mean relative score: {run.metrics.mean_score?.toFixed?.(3) ?? "n/a"}</li>
          </ul>
        </section>
      ))}
    </div>
  );
}

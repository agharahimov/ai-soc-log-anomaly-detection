import { useEffect, useState } from "react";
import { api } from "../api/client";
import type { DetectionSummary } from "../types";

export function ModelSummaryPage() {
  const [summary, setSummary] = useState<DetectionSummary | null>(null);

  useEffect(() => {
    api.detectionSummary<DetectionSummary>().then(setSummary).catch(console.error);
  }, []);

  if (!summary) {
    return <p>Loading model summary...</p>;
  }

  return (
    <div className="page-grid">
      <section className="card">
        <h2>Detection Summary</h2>
        <p>{summary.comparison.message}</p>
        <ul className="inline-list">
          <li>AI alerts: {summary.comparison.ai_alerts}</li>
          <li>Rule alerts: {summary.comparison.rule_alerts}</li>
        </ul>
      </section>

      {summary.runs.map((run) => (
        <section className="card" key={run.id}>
          <h3>
            Run #{run.id}: {run.model_type}
          </h3>
          <p>{run.notes}</p>
          <ul className="inline-list">
            <li>Threshold: {run.threshold}</li>
            <li>Contamination: {run.contamination}</li>
            <li>Features: {run.feature_summary.feature_count}</li>
            <li>Mean score: {run.metrics.mean_score?.toFixed?.(3) ?? "n/a"}</li>
          </ul>
          <p className="muted">
            TODO: extend this page with analyst-supplied validation labels and adversarial test scenarios.
          </p>
        </section>
      ))}
    </div>
  );
}

import { useEffect, useState } from "react";
import { Area, AreaChart, CartesianGrid, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "../api/client";
import { StatCard } from "../components/StatCard";
import type { DashboardMetrics } from "../types";

export function DashboardPage() {
  const [data, setData] = useState<DashboardMetrics | null>(null);

  useEffect(() => {
    api.dashboard<DashboardMetrics>().then(setData).catch(console.error);
  }, []);

  if (!data) {
    return <p>Loading dashboard...</p>;
  }

  const severityData = Object.entries(data.severity_breakdown).map(([name, value]) => ({ name, value }));

  return (
    <div className="page-grid">
      <section className="hero card">
        <p className="eyebrow">SOC Dashboard</p>
        <h2>Visibility first, certainty second.</h2>
        <p>
          This educational platform prioritizes log integrity, anomaly triage, investigation workflow,
          and model blind spots over perfect detection accuracy.
        </p>
      </section>

      <div className="stats-grid">
        <StatCard label="Total Logs" value={data.total_logs} />
        <StatCard label="Total Alerts" value={data.total_alerts} />
        <StatCard label="Changed Files" value={data.integrity.changed_files} helper="Checksum changed on re-upload" />
        <StatCard label="Rule-Only Suspicious" value={data.model_limits.rule_only_suspicious} helper="Potential AI misses" />
      </div>

      <section className="card chart-card">
        <h3>Anomaly Trend</h3>
        <ResponsiveContainer width="100%" height={260}>
          <AreaChart data={data.anomaly_trend}>
            <defs>
              <linearGradient id="trend" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#ef4444" stopOpacity={0.8} />
                <stop offset="95%" stopColor="#ef4444" stopOpacity={0.05} />
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
            <XAxis dataKey="bucket" stroke="#94a3b8" />
            <YAxis stroke="#94a3b8" />
            <Tooltip />
            <Area type="monotone" dataKey="count" stroke="#ef4444" fill="url(#trend)" />
          </AreaChart>
        </ResponsiveContainer>
      </section>

      <section className="card chart-card">
        <h3>Alert Severity</h3>
        <ResponsiveContainer width="100%" height={260}>
          <PieChart>
            <Pie data={severityData} dataKey="value" nameKey="name" outerRadius={90} fill="#f97316" label />
            <Tooltip />
          </PieChart>
        </ResponsiveContainer>
      </section>

      <section className="card">
        <h3>Integrity and Reliability</h3>
        <ul className="inline-list">
          <li>Missing timestamps: {data.integrity.missing_timestamps}</li>
          <li>Out-of-order timestamps: {data.integrity.out_of_order}</li>
          <li>Parsing failures: {data.integrity.parse_failures}</li>
        </ul>
      </section>

      <section className="card">
        <h3>Detection Gaps</h3>
        <p>{data.model_limits.message}</p>
        <ul className="inline-list">
          <li>Low confidence anomalies: {data.model_limits.low_confidence_alerts}</li>
          <li>Marked false positives: {data.model_limits.false_positives_marked}</li>
          <li>Rule-only suspicious events: {data.model_limits.rule_only_suspicious}</li>
        </ul>
      </section>
    </div>
  );
}

import { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, Cell, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "../api/client";
import { StatCard } from "../components/StatCard";
import type { DashboardMetrics } from "../types";

export function DashboardPage() {
  const [data, setData] = useState<DashboardMetrics | null>(null);

  const [error, setError] = useState("");

  useEffect(() => {
    api.dashboard<DashboardMetrics>().then(setData).catch((err) => setError(err.message));
  }, []);

  if (error) return <p role="alert">{error}</p>;
  if (!data) {
    return <p role="status">Loading dashboard…</p>;
  }

  const severityColors = { low: "#60a5fa", medium: "#f59e0b", high: "#f87171", critical: "#c084fc" };
  const severityData = Object.entries(data.severity_breakdown).map(([name, value]) => ({
    name, value, color: severityColors[name as keyof typeof severityColors] ?? "#94a3b8"
  }));

  return (
    <div className="page-grid">
      <h2>Dashboard</h2>
      <div className="stats-grid">
        <StatCard label="Total Logs" value={data.total_logs} />
        <StatCard label="Total Alerts" value={data.total_alerts} />
        <StatCard label="Changed Files" value={data.integrity.changed_files} helper="Checksum changed on re-upload" />
        <StatCard label="Rule-Only Events" value={data.model_limits.rule_only_suspicious} helper="Across stored alerts" />
      </div>

      <div className="chart-grid">
      <section className="card chart-card">
        <h3>Alerts by Active Hour (UTC)</h3>
        {!data.anomaly_trend.length && <p className="muted">Load logs and run detection to populate this chart.</p>}
        <ResponsiveContainer width="100%" height={215}>
          <BarChart data={data.anomaly_trend}>
            <CartesianGrid strokeDasharray="3 3" stroke="#334155" vertical={false} />
            <XAxis dataKey="bucket" tickFormatter={(value: string) => value.slice(5)} stroke="#94a3b8" />
            <YAxis allowDecimals={false} width={30} stroke="#94a3b8" />
            <Tooltip contentStyle={{ background: "#111827", borderColor: "#334155" }} itemStyle={{ color: "#e2e8f0" }} />
            <Bar isAnimationActive={false} dataKey="count" name="Alerts" fill="#f97316" maxBarSize={38} />
          </BarChart>
        </ResponsiveContainer>
      </section>

      <section className="card chart-card">
        <h3>Alert Severity</h3>
        <ResponsiveContainer width="100%" height={215}>
          <PieChart>
            <Pie isAnimationActive={false} data={severityData} dataKey="value" nameKey="name"
              outerRadius={72} label={({ name, value }) => `${name} ${value}`}>
              {severityData.map((item) => <Cell key={item.name} fill={item.color} />)}
            </Pie>
            <Tooltip contentStyle={{ background: "#111827", borderColor: "#334155" }} itemStyle={{ color: "#e2e8f0" }} />
          </PieChart>
        </ResponsiveContainer>
      </section>

      </div>
      <section className="card">
        <h3>Integrity and Reliability</h3>
        <ul className="inline-list">
          <li>Missing timestamps: {data.integrity.missing_timestamps}</li>
          <li>Invalid timestamps: {data.integrity.invalid_timestamps}</li>
          <li>Out-of-order timestamps: {data.integrity.out_of_order}</li>
          <li>Parsing failures: {data.integrity.parse_failures}</li>
        </ul>
      </section>

      <section className="card">
        <h3>Triage</h3>
        <ul className="inline-list">
          <li>ML alerts: {data.alert_types.ai ?? 0}</li>
          <li>Rule alerts: {data.alert_types.rule ?? 0}</li>
          <li>Marked false positives: {data.model_limits.false_positives_marked}</li>
        </ul>
      </section>
    </div>
  );
}

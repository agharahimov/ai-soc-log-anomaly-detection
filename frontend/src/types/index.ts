export type DashboardMetrics = {
  total_logs: number;
  total_alerts: number;
  severity_breakdown: Record<string, number>;
  alert_types: Record<string, number>;
  alert_statuses: Record<string, number>;
  anomaly_trend: Array<{ bucket: string; count: number }>;
  integrity: {
    changed_files: number;
    missing_timestamps: number;
    out_of_order: number;
    parse_failures: number;
  };
  model_limits: {
    message: string;
    low_confidence_alerts: number;
    false_positives_marked: number;
    rule_only_suspicious: number;
  };
};

export type LogEvent = {
  id: number;
  log_file_id: number;
  timestamp: string | null;
  source: string;
  hostname: string | null;
  user: string | null;
  ip_address: string | null;
  event_type: string;
  severity: string;
  message: string;
  raw_log: string;
  parsed_fields: Record<string, unknown>;
  parser_name: string;
  ingest_error: string | null;
  missing_fields_count: number;
  timestamp_issue: string | null;
};

export type Alert = {
  id: number;
  event_id: number;
  model_run_id: number | null;
  alert_type: string;
  status: string;
  severity: string;
  title: string;
  reason: string;
  explanation: string | null;
  anomaly_score: number | null;
  confidence: number | null;
  rule_name: string | null;
  related_user: string | null;
  related_host: string | null;
  related_ip: string | null;
  notes: string;
  created_at: string;
  updated_at: string;
  event: {
    timestamp: string | null;
    event_type: string | null;
    message: string | null;
    raw_log: string | null;
    source: string | null;
    hostname: string | null;
    user: string | null;
    ip_address: string | null;
  };
  analyst_notes?: Array<{ id: number; note: string; created_at: string }>;
  neighboring_events?: Array<{
    id: number;
    timestamp: string;
    event_type: string;
    severity: string;
    message: string;
    user: string | null;
    hostname: string | null;
    ip_address: string | null;
    raw_log: string;
  }>;
};

export type DetectionSummary = {
  runs: Array<{
    id: number;
    name: string;
    model_type: string;
    threshold: number;
    contamination: number;
    trained_at: string;
    feature_summary: { feature_count: number; features: string[] };
    metrics: Record<string, number>;
    notes: string;
  }>;
  comparison: {
    ai_alerts: number;
    rule_alerts: number;
    message: string;
  };
};

export type DatasetInfo = {
  name: string;
  format: string;
};

export type MissedAttack = {
  timestamp: string | null;
  user: string | null;
  host: string | null;
  ip: string | null;
  event_type: string;
  ai_score: number | null;
  reason: string;
  rule_trigger: string;
  risk_level: "low" | "moderate" | "high";
};

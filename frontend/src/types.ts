export interface ApiErrorBody { code: string; message: string; report?: InputReport | null }

export interface InputReport {
  dataset_id: string; ok: boolean; n_rows: number; n_columns: number;
  missing_required: string[]; unsupported_columns: string[]; malformed: Record<string, number>;
  errors: string[]; warnings: string[]; has_ground_truth: boolean; has_family_truth: boolean;
  context_columns: string[]; evaluation: string;
}

export interface Dataset {
  id: string; name: string; status: "available" | "planned"; description: string;
  required_columns: string[]; context_columns: string[];
  label_column: string | null; family_column: string | null; notes: string[];
}

export interface BinaryMetrics {
  tn: number; fp: number; fn: number; tp: number; accuracy: number; balanced_accuracy: number;
  attack_precision: number; attack_recall: number; attack_f1: number; macro_f1: number;
  false_positive_rate: number | null; false_negative_rate: number | null;
  roc_auc?: number; average_precision?: number;
}
export interface FamilyRecall { family: string; support: number; detected: number; missed: number; recall: number }
export interface Metrics { binary: BinaryMetrics; family_recall?: FamilyRecall[]; source: string }

export interface Summary {
  n_flows: number; n_alerts: number; alert_rate: number | null;
  severity_counts: Record<string, number>;
  score_histogram: { edges: number[]; all: number[]; alerts: number[] };
  family_counts: Record<string, number>;
}

export interface Run {
  id: string; created_at: string; finished_at: string | null; mode: "analysis" | "replay";
  status: "running" | "completed" | "failed" | "cancelled" | "interrupted";
  dataset_id: string; filename: string | null; n_rows: number; n_processed: number; n_alerts: number;
  threshold: number; model_name: string; model_version: string; has_ground_truth: boolean;
  validation: InputReport | null; summary: Summary | null; metrics: Metrics | null; error: string | null;
}

export interface Alert {
  id: number; run_id: string; row_index: number; flow_id: string; detected_at: string;
  flow_time: string | null; severity: string; score: number; threshold: number;
  predicted_family: string | null; family_confidence: number | null;
  src_ip: string | null; src_port: string | null; dst_ip: string | null; dst_port: string | null;
  protocol: string | null;
  prediction: { attack: boolean; family: string | null; score: number; severity: string };
  ground_truth: { label: number; family: string | null } | null;
  features?: Record<string, string | number | null>;
}
export interface AlertPage { total: number; offset: number; limit: number; items: Alert[] }

export interface ModelInfo {
  app_version: string; limitations: string[]; training_data: string; preprocessing: string;
  attack_families: string[];
  binary_model: { name: string; version: string; algorithm: string; output: string; threshold: number;
    threshold_rule: string; threshold_budget_fpr: number | null; fit_rows: number | null };
  family_model: { name: string; version: string; algorithm: string; selection: string | null;
    classes: string[]; applied_to: string };
  features: { name: string; type: string }[];
}

export type Row = Record<string, string>;
export interface Experiments {
  available: boolean; message?: string; generated_utc?: string; scope?: string;
  environment?: Record<string, string>; input_sha256?: Record<string, string>;
  audit?: Record<string, number>; article_comparison_summary?: { match: number; [k: string]: unknown };
  model_comparison: Row[]; frozen_budget: Row[]; family_recall: Row[]; article_comparison: Row[];
}

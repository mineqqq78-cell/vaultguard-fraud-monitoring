export type User = {
  id: number;
  name: string;
  email: string;
  role: "admin" | "analyst";
  active: boolean;
};
export type RiskLevel = "thap" | "trung_binh" | "cao" | "nghiem_trong";
export type Rule = {
  id: number;
  code: string;
  condition?: string;
  name: string;
  description: string;
  threshold: number;
  weight: number;
  severity: string;
  enabled: boolean;
  version: number;
  trigger_count: number;
};
export type Prediction = {
  id: number;
  ml_probability: number;
  rule_score: number;
  hybrid_score: number;
  risk_level: RiskLevel;
  model_version: string;
  details: {
    model: string;
    alpha: number;
    alert_threshold: number;
    rules: Rule[];
    unavailable_rules: string[];
    features: {
      feature: string;
      value: number;
      contribution: number;
      direction: string;
    }[];
    explanation_space: string;
  };
};
export type Transaction = {
  id: number;
  code: string;
  step: number;
  type: string;
  amount: number;
  nameOrig: string;
  nameDest: string;
  status: string;
  prediction: Prediction | null;
  alert_id?: number;
  import_id?: number | null;
  source?: string;
  source_file?: string;
  source_row?: number;
};
export type Alert = {
  id: number;
  status: string;
  conclusion: string;
  owner_id: number | null;
  owner_name: string | null;
  created_at: string;
  transaction: Transaction;
  notes?: { id: number; author: string; content: string; created_at: string }[];
  history?: { id: number; author: string; event: string; created_at: string }[];
};
export type Page<T> = {
  items: T[];
  total: number;
  page: number;
  page_size: number;
};
export type Dashboard = {
  total_transactions: number;
  analyzed: number;
  flagged: number;
  high_risk: number;
  open_alerts: number;
  alert_rate: number;
  total_amount: number;
  flagged_amount: number;
  average_risk: number;
  step_min: number;
  step_max: number;
  source: string;
  risk_distribution: { name: RiskLevel; value: number }[];
  type_distribution: { name: string; value: number; amount: number }[];
  timeline: {
    step: number;
    transactions: number;
    analyzed: number;
    alerts: number;
  }[];
  top_rules: { code: string; name: string; count: number }[];
  recent: Transaction[];
  alert_statuses: { name: string; value: number }[];
};
export type Metric = {
  accuracy: number;
  precision: number;
  recall: number;
  f1: number;
  pr_auc: number;
  roc_auc: number;
  fp: number;
  fn: number;
  tp: number;
  tn: number;
  inference_ms: number;
  threshold: number;
  rows: number;
  alerts_per_10000: number;
};
export type Evaluation = {
  version: string;
  mode: string;
  chosen_model: string;
  alpha: number;
  created_at: string;
  test: Record<string, Metric>;
  validation: Record<string, Metric>;
  curves: Record<
    string,
    { precision: number[]; recall: number[]; fpr: number[]; tpr: number[] }
  >;
  feature_importance: { feature: string; importance: number }[];
  shap: {
    samples?: number;
    mean_abs?: Record<string, number>;
    reason?: string;
  };
  split_manifest: {
    splits: Record<
      string,
      { min_step: number; max_step: number; rows: number; fraud: number }
    >;
  };
  limitations: string[];
  training: Record<string, unknown>;
};
export type ChatMessage = {
  id: string;
  role: "user" | "model";
  text: string;
  error?: boolean;
};
export type ChatContextTarget = {
  alertId?: number;
  transactionId?: number;
  label?: string;
};
export type ChatResponse = {
  reply: string;
  model: string;
  context_summary: {
    total_transactions: number;
    open_alerts: number;
    alert_id: number | null;
    transaction_id: number | null;
  };
};

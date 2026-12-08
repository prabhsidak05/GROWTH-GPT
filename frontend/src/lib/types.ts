export type RoleType = "owner" | "admin" | "analyst" | "viewer";

export interface User {
  id: string;
  email: string;
  full_name: string;
  avatar_url?: string | null;
  auth_provider: string;
  created_at: string;
}

export interface TokenPair {
  access_token: string;
  refresh_token: string;
  token_type: string;
  user: User;
}

export interface Workspace {
  id: string;
  name: string;
  slug: string;
  industry: string;
  plan_tier: string;
  currency: string;
  target_mrr: number;
  role: RoleType;
  created_at: string;
}

export interface WorkspaceMember {
  id: string;
  user_id: string;
  email: string;
  full_name: string;
  role: RoleType;
  joined_at: string;
}

export interface KPISummary {
  workspace_id: string;
  workspace_name: string;
  currency: string;
  mrr: number;
  arr: number;
  mrr_growth_pct: number;
  net_revenue_retention_pct: number;
  logo_churn_pct: number;
  customers: number;
  cac: number;
  ltv: number;
  ltv_cac_ratio: number;
  cac_payback_months: number;
  pipeline_value: number;
  win_rate: number;
  nps: number;
  target_mrr: number;
  target_attainment_pct: number;
  total_channel_spend: number;
  blended_channel_roi_pct: number;
  latest_period: string | null;
}

export interface MetricSnapshot {
  id: string;
  period_date: string;
  mrr: number;
  arr: number;
  new_mrr: number;
  expansion_mrr: number;
  churned_mrr: number;
  customers: number;
  new_customers: number;
  churned_customers: number;
  cac: number;
  ltv: number;
  pipeline_value: number;
  win_rate: number;
  nps: number;
  source: string;
}

export interface ChannelMetric {
  id: string;
  channel_name: string;
  spend: number;
  leads: number;
  qualified_leads: number;
  conversions: number;
  revenue: number;
  roi_pct: number;
  period_label: string;
}

export interface FunnelStage {
  id: string;
  stage_name: string;
  stage_order: number;
  count: number;
  conversion_rate: number;
  avg_days_in_stage: number;
}

export interface CohortRetention {
  id: string;
  cohort_month: string;
  month_0: number;
  month_1: number;
  month_2: number;
  month_3: number;
  month_4: number;
  month_5: number;
}

export interface CRMProviderInfo {
  provider: string;
  display_name: string;
  category: string;
  description: string;
  default_scopes: string[];
  oauth_mode: string;
}

export interface CRMIntegration {
  id: string;
  provider: string;
  status: string;
  external_account_id: string;
  external_account_name: string;
  access_token_masked: string;
  refresh_token_present: boolean;
  scopes: string[];
  synced_records: number;
  last_synced_at?: string | null;
  metadata_json: Record<string, unknown>;
}

export interface AISummary {
  id: string;
  focus_area: string;
  headline: string;
  executive_summary: string;
  key_wins: string[];
  risk_alerts: string[];
  model_used: string;
  generated_at: string;
}

export interface GrowthRecommendation {
  id: string;
  title: string;
  category: string;
  rationale: string;
  action_steps: string[];
  impact_score: number;
  confidence_score: number;
  effort_score: number;
  priority_score: number;
  expected_arr_lift: number;
  status: "new" | "in_progress" | "completed" | "dismissed";
  created_at: string;
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  model_used: string;
  tokens_used: number;
  created_at: string;
}

export interface ChatSession {
  id: string;
  title: string;
  created_at: string;
  updated_at: string;
  messages: ChatMessage[];
}

export interface AuditLog {
  id: string;
  workspace_id: string;
  user_id?: string | null;
  action: string;
  resource_type: string;
  resource_id?: string | null;
  details_json: Record<string, unknown>;
  created_at: string;
}

export interface SystemHealth {
  status: string;
  service: string;
  version: string;
  database: {
    configured_backend: string;
    sqlalchemy_dialect: string;
    driver: string;
    supported_backends: string[];
    supabase_sdk_configured: boolean;
    healthy: boolean;
  };
  supabase: {
    configured: boolean;
    mode: string;
  };
  openai_configured: boolean;
  google_oauth_configured: boolean;
}

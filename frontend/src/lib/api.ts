import {
  AISummary,
  AuditLog,
  CRMIntegration,
  CRMProviderInfo,
  ChannelMetric,
  ChatSession,
  CohortRetention,
  FunnelStage,
  GrowthRecommendation,
  KPISummary,
  MetricSnapshot,
  RoleType,
  SystemHealth,
  TokenPair,
  Workspace,
  WorkspaceMember,
} from "./types";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

async function request<T>(
  path: string,
  options: RequestInit = {},
  token?: string | null
): Promise<T> {
  const headers: Record<string, string> = {
    ...(options.headers as Record<string, string> | undefined),
  };
  if (!(options.body instanceof FormData)) {
    headers["Content-Type"] = headers["Content-Type"] || "application/json";
  }
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const errBody = await res.json();
      if (errBody.detail) detail = typeof errBody.detail === "string" ? errBody.detail : JSON.stringify(errBody.detail);
    } catch {
      // ignore non-json error bodies
    }
    throw new ApiError(detail, res.status);
  }

  if (res.status === 204) {
    return undefined as T;
  }
  return res.json() as Promise<T>;
}

export const api = {
  health: () => request<SystemHealth>("/health"),

  demoLogin: () => request<TokenPair>("/auth/demo-login", { method: "POST" }),

  login: (email: string, password: string) =>
    request<TokenPair>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),

  register: (payload: { email: string; full_name: string; password: string; workspace_name?: string }) =>
    request<TokenPair>("/auth/register", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  googleOAuthUrl: () => request<{ authorization_url: string; state: string; mode: string }>("/auth/google/url"),

  googleOAuthCallback: (payload: { code: string; state?: string; email?: string; full_name?: string }) =>
    request<TokenPair>("/auth/google/callback", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  listWorkspaces: (token: string) => request<Workspace[]>("/workspaces", {}, token),

  createWorkspace: (
    token: string,
    payload: { name: string; industry: string; target_mrr: number }
  ) =>
    request<Workspace>(
      "/workspaces",
      { method: "POST", body: JSON.stringify(payload) },
      token
    ),

  updateWorkspace: (
    token: string,
    workspaceId: string,
    payload: { name?: string; industry?: string; target_mrr?: number }
  ) =>
    request<Workspace>(
      `/workspaces/${workspaceId}`,
      { method: "PATCH", body: JSON.stringify(payload) },
      token
    ),

  listMembers: (token: string, workspaceId: string) =>
    request<WorkspaceMember[]>(`/workspaces/${workspaceId}/members`, {}, token),

  inviteMember: (
    token: string,
    workspaceId: string,
    payload: { email: string; full_name?: string; role: RoleType }
  ) =>
    request<WorkspaceMember>(
      `/workspaces/${workspaceId}/members`,
      { method: "POST", body: JSON.stringify(payload) },
      token
    ),

  updateMemberRole: (token: string, workspaceId: string, memberId: string, role: RoleType) =>
    request<WorkspaceMember>(
      `/workspaces/${workspaceId}/members/${memberId}`,
      { method: "PATCH", body: JSON.stringify({ role }) },
      token
    ),

  removeMember: (token: string, workspaceId: string, memberId: string) =>
    request<void>(`/workspaces/${workspaceId}/members/${memberId}`, { method: "DELETE" }, token),

  getKPIs: (token: string, workspaceId: string) =>
    request<KPISummary>(`/workspaces/${workspaceId}/kpis`, {}, token),

  getTimeseries: (token: string, workspaceId: string) =>
    request<MetricSnapshot[]>(`/workspaces/${workspaceId}/revenue-timeseries?limit=12`, {}, token),

  getChannels: (token: string, workspaceId: string) =>
    request<ChannelMetric[]>(`/workspaces/${workspaceId}/channels`, {}, token),

  getFunnel: (token: string, workspaceId: string) =>
    request<FunnelStage[]>(`/workspaces/${workspaceId}/funnel`, {}, token),

  getCohorts: (token: string, workspaceId: string) =>
    request<CohortRetention[]>(`/workspaces/${workspaceId}/cohorts`, {}, token),

  ingestMetric: (
    token: string,
    workspaceId: string,
    record: {
      period_date: string;
      mrr: number;
      new_mrr: number;
      expansion_mrr: number;
      churned_mrr: number;
      customers: number;
      cac: number;
      ltv: number;
      pipeline_value: number;
    }
  ) =>
    request<MetricSnapshot[]>(
      `/workspaces/${workspaceId}/metrics/ingest`,
      { method: "POST", body: JSON.stringify({ records: [record] }) },
      token
    ),

  ingestCsv: (token: string, workspaceId: string, file: File) => {
    const formData = new FormData();
    formData.append("file", file);
    return request<MetricSnapshot[]>(
      `/workspaces/${workspaceId}/metrics/ingest-csv`,
      { method: "POST", body: formData },
      token
    );
  },

  listProviders: (token: string, workspaceId: string) =>
    request<CRMProviderInfo[]>(`/workspaces/${workspaceId}/integrations/providers`, {}, token),

  listIntegrations: (token: string, workspaceId: string) =>
    request<CRMIntegration[]>(`/workspaces/${workspaceId}/integrations`, {}, token),

  startCrmOAuth: (token: string, workspaceId: string, provider: string) =>
    request<{ provider: string; authorization_url: string; state: string; mode: string }>(
      `/workspaces/${workspaceId}/integrations/${provider}/oauth/start`,
      { method: "POST" },
      token
    ),

  completeCrmOAuth: (token: string, workspaceId: string, provider: string, state: string) =>
    request<CRMIntegration>(
      `/workspaces/${workspaceId}/integrations/${provider}/oauth/callback`,
      { method: "POST", body: JSON.stringify({ code: "sandbox_oauth_grant", state }) },
      token
    ),

  syncIntegration: (token: string, workspaceId: string, integrationId: string) =>
    request<{
      synced_records: number;
      pipeline_delta: number;
      new_mrr_delta: number;
      summary: string;
    }>(`/workspaces/${workspaceId}/integrations/${integrationId}/sync`, { method: "POST" }, token),

  disconnectIntegration: (token: string, workspaceId: string, integrationId: string) =>
    request<void>(`/workspaces/${workspaceId}/integrations/${integrationId}`, { method: "DELETE" }, token),

  getAISummary: (token: string, workspaceId: string) =>
    request<AISummary>(`/workspaces/${workspaceId}/ai/summary`, {}, token),

  generateAISummary: (token: string, workspaceId: string, focusArea: string) =>
    request<AISummary>(
      `/workspaces/${workspaceId}/ai/summary/generate`,
      { method: "POST", body: JSON.stringify({ focus_area: focusArea }) },
      token
    ),

  listRecommendations: (token: string, workspaceId: string) =>
    request<GrowthRecommendation[]>(`/workspaces/${workspaceId}/ai/recommendations`, {}, token),

  generateRecommendations: (token: string, workspaceId: string) =>
    request<GrowthRecommendation[]>(
      `/workspaces/${workspaceId}/ai/recommendations/generate`,
      { method: "POST" },
      token
    ),

  updateRecommendationStatus: (
    token: string,
    workspaceId: string,
    recId: string,
    status: GrowthRecommendation["status"]
  ) =>
    request<GrowthRecommendation>(
      `/workspaces/${workspaceId}/ai/recommendations/${recId}`,
      { method: "PATCH", body: JSON.stringify({ status }) },
      token
    ),

  listChatSessions: (token: string, workspaceId: string) =>
    request<ChatSession[]>(`/workspaces/${workspaceId}/ai/chat/sessions`, {}, token),

  getChatSession: (token: string, workspaceId: string, sessionId: string) =>
    request<ChatSession>(`/workspaces/${workspaceId}/ai/chat/sessions/${sessionId}`, {}, token),

  sendChatMessage: (token: string, workspaceId: string, message: string, sessionId?: string) =>
    request<{
      session_id: string;
      title: string;
      user_message: { id: string; role: "user"; content: string; model_used: string; tokens_used: number; created_at: string };
      assistant_message: { id: string; role: "assistant"; content: string; model_used: string; tokens_used: number; created_at: string };
    }>(
      `/workspaces/${workspaceId}/ai/chat`,
      { method: "POST", body: JSON.stringify({ message, session_id: sessionId || null }) },
      token
    ),

  listAuditLogs: (token: string, workspaceId: string) =>
    request<AuditLog[]>(`/workspaces/${workspaceId}/audit-logs`, {}, token),
};

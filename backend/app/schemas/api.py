from datetime import date, datetime
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, ConfigDict, EmailStr, Field


RoleType = Literal["owner", "admin", "analyst", "viewer"]
RecStatusType = Literal["new", "in_progress", "completed", "dismissed"]


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    email: str
    full_name: str
    avatar_url: Optional[str] = None
    auth_provider: str
    created_at: datetime


class TokenPairResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserResponse


class RegisterRequest(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=120)
    password: str = Field(min_length=6, max_length=128)
    workspace_name: Optional[str] = Field(default=None, max_length=140)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class RefreshRequest(BaseModel):
    refresh_token: str


class GoogleOAuthCallbackRequest(BaseModel):
    code: str
    state: Optional[str] = None
    email: Optional[EmailStr] = None
    full_name: Optional[str] = None


class WorkspaceResponse(BaseModel):
    id: str
    name: str
    slug: str
    industry: str
    plan_tier: str
    currency: str
    target_mrr: float
    role: str
    created_at: datetime


class WorkspaceCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=140)
    industry: str = Field(default="B2B SaaS", max_length=80)
    plan_tier: str = Field(default="growth", max_length=32)
    currency: str = Field(default="USD", max_length=8)
    target_mrr: float = Field(default=150000.0, gt=0)


class WorkspaceUpdateRequest(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=140)
    industry: Optional[str] = Field(default=None, max_length=80)
    plan_tier: Optional[str] = Field(default=None, max_length=32)
    target_mrr: Optional[float] = Field(default=None, gt=0)


class MemberResponse(BaseModel):
    id: str
    user_id: str
    email: str
    full_name: str
    role: str
    joined_at: datetime


class MemberInviteRequest(BaseModel):
    email: EmailStr
    full_name: Optional[str] = Field(default=None, max_length=120)
    role: RoleType = "analyst"


class MemberRoleUpdateRequest(BaseModel):
    role: RoleType


class MetricSnapshotResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    period_date: date
    mrr: float
    arr: float
    new_mrr: float
    expansion_mrr: float
    churned_mrr: float
    customers: int
    new_customers: int
    churned_customers: int
    cac: float
    ltv: float
    pipeline_value: float
    win_rate: float
    nps: float
    source: str


class MetricIngestItem(BaseModel):
    period_date: date
    mrr: float = Field(ge=0)
    new_mrr: float = Field(default=0.0, ge=0)
    expansion_mrr: float = Field(default=0.0, ge=0)
    churned_mrr: float = Field(default=0.0, ge=0)
    customers: int = Field(ge=0)
    new_customers: int = Field(default=0, ge=0)
    churned_customers: int = Field(default=0, ge=0)
    cac: float = Field(default=0.0, ge=0)
    ltv: float = Field(default=0.0, ge=0)
    pipeline_value: float = Field(default=0.0, ge=0)
    win_rate: float = Field(default=22.0, ge=0, le=100)
    nps: float = Field(default=42.0, ge=-100, le=100)


class MetricIngestRequest(BaseModel):
    records: List[MetricIngestItem] = Field(min_length=1)


class ChannelMetricResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    channel_name: str
    spend: float
    leads: int
    qualified_leads: int
    conversions: int
    revenue: float
    roi_pct: float
    period_label: str


class FunnelStageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    stage_name: str
    stage_order: int
    count: int
    conversion_rate: float
    avg_days_in_stage: float


class CohortRetentionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    cohort_month: str
    month_0: float
    month_1: float
    month_2: float
    month_3: float
    month_4: float
    month_5: float


class IntegrationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    provider: str
    status: str
    external_account_id: str
    external_account_name: str
    access_token_masked: str
    refresh_token_present: bool
    scopes: List[str]
    synced_records: int
    last_synced_at: Optional[datetime] = None
    metadata_json: Dict[str, Any]


class OAuthStartResponse(BaseModel):
    provider: str
    authorization_url: str
    state: str
    mode: str
    scopes: List[str]


class OAuthCallbackRequest(BaseModel):
    code: str = Field(default="sandbox_auth_code")
    state: Optional[str] = None
    redirect_uri: Optional[str] = None


class AISummaryGenerateRequest(BaseModel):
    focus_area: str = Field(default="overall", max_length=64)


class AISummaryResponse(BaseModel):
    id: str
    focus_area: str
    headline: str
    executive_summary: str
    key_wins: List[str]
    risk_alerts: List[str]
    model_used: str
    generated_at: datetime


class RecommendationResponse(BaseModel):
    id: str
    title: str
    category: str
    rationale: str
    action_steps: List[str]
    impact_score: int
    confidence_score: int
    effort_score: int
    priority_score: float
    expected_arr_lift: float
    status: str
    created_at: datetime


class RecommendationUpdateRequest(BaseModel):
    status: RecStatusType


class ChatRequest(BaseModel):
    session_id: Optional[str] = None
    message: str = Field(min_length=1, max_length=4000)


class ChatMessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    role: str
    content: str
    model_used: str
    tokens_used: int
    created_at: datetime


class ChatSessionResponse(BaseModel):
    id: str
    title: str
    created_at: datetime
    updated_at: datetime
    messages: List[ChatMessageResponse] = []


class AuditLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    workspace_id: str
    user_id: Optional[str] = None
    action: str
    resource_type: str
    resource_id: Optional[str] = None
    details_json: Dict[str, Any]
    created_at: datetime

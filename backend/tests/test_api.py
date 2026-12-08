from app.db.engine import normalize_database_url
from app.main import app


def test_openapi_has_25_plus_rest_endpoints(client):
    paths = app.openapi()["paths"]
    endpoint_count = sum(
        len([m for m in methods.keys() if m in {"get", "post", "put", "patch", "delete"}])
        for methods in paths.values()
    )
    assert endpoint_count >= 28, f"Expected >=28 REST operations, got {endpoint_count}"


def test_database_url_normalization_across_dialects():
    assert normalize_database_url("postgresql://user:pass@host:5432/db") == "postgresql+psycopg://user:pass@host:5432/db"
    assert normalize_database_url("postgres://user:pass@host:5432/db") == "postgresql+psycopg://user:pass@host:5432/db"
    assert normalize_database_url("mysql://user:pass@host:3306/db") == "mysql+pymysql://user:pass@host:3306/db"
    assert (
        normalize_database_url("supabase://user:pass@db.supabase.co:5432/postgres", "supabase")
        == "postgresql+psycopg://user:pass@db.supabase.co:5432/postgres?sslmode=require"
    )


def test_health_and_architecture_endpoints(client):
    res = client.get("/api/v1/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "healthy"
    assert body["database"]["supported_backends"] == ["postgresql", "mysql", "supabase", "sqlite"]

    arch = client.get("/api/v1/system/architecture")
    assert arch.status_code == 200
    assert "salesforce" in arch.json()["crm_connectors"]
    assert "hubspot" in arch.json()["crm_connectors"]


def test_auth_register_login_refresh_and_google_oauth(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "founder@nebula.ai",
            "full_name": "Elena Vance",
            "password": "StrongPassword123!",
            "workspace_name": "Nebula AI",
        },
    )
    assert reg.status_code == 201
    tokens = reg.json()
    assert tokens["user"]["email"] == "founder@nebula.ai"

    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {tokens['access_token']}"})
    assert me.status_code == 200
    assert me.json()["full_name"] == "Elena Vance"

    refreshed = client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert refreshed.status_code == 200
    assert refreshed.json()["access_token"]

    google_url = client.get("/api/v1/auth/google/url")
    assert google_url.status_code == 200
    state = google_url.json()["state"]

    google_cb = client.post(
        "/api/v1/auth/google/callback",
        json={
            "code": "sandbox_google_code",
            "state": state,
            "email": "sso-user@nebula.ai",
            "full_name": "Sam OAuth",
        },
    )
    assert google_cb.status_code == 200
    assert google_cb.json()["user"]["auth_provider"] == "google"


def test_multi_tenant_isolation_and_rbac(client):
    owner_login = client.post("/api/v1/auth/demo-login")
    assert owner_login.status_code == 200
    owner_token = owner_login.json()["access_token"]
    owner_headers = {"Authorization": f"Bearer {owner_token}"}

    ws_list = client.get("/api/v1/workspaces", headers=owner_headers).json()
    assert len(ws_list) >= 2
    acme_ws = next(w for w in ws_list if w["slug"] == "acme-cloud-ai")

    # Viewer login
    viewer_login = client.post(
        "/api/v1/auth/login",
        json={"email": "jordan@growthgpt.io", "password": "GrowthGPT2026!"},
    )
    assert viewer_login.status_code == 200
    viewer_headers = {"Authorization": f"Bearer {viewer_login.json()['access_token']}"}

    # Viewer can read KPIs
    kpis = client.get(f"/api/v1/workspaces/{acme_ws['id']}/kpis", headers=viewer_headers)
    assert kpis.status_code == 200
    assert kpis.json()["mrr"] > 0

    # Viewer cannot ingest metrics (requires analyst+)
    denied_ingest = client.post(
        f"/api/v1/workspaces/{acme_ws['id']}/metrics/ingest",
        headers=viewer_headers,
        json={"records": [{"period_date": "2027-01-01", "mrr": 240000, "customers": 220}]},
    )
    assert denied_ingest.status_code == 403

    # Outsider cannot access Acme workspace at all
    outsider = client.post(
        "/api/v1/auth/register",
        json={"email": "outsider@other.co", "full_name": "Outsider User", "password": "Password123!"},
    )
    outsider_headers = {"Authorization": f"Bearer {outsider.json()['access_token']}"}
    forbidden = client.get(f"/api/v1/workspaces/{acme_ws['id']}/kpis", headers=outsider_headers)
    assert forbidden.status_code == 403

    # Owner invites a new analyst member and updates role
    invite = client.post(
        f"/api/v1/workspaces/{acme_ws['id']}/members",
        headers=owner_headers,
        json={"email": "growth.lead@acme.ai", "full_name": "Priya Nair", "role": "analyst"},
    )
    assert invite.status_code == 201
    member_id = invite.json()["id"]

    role_update = client.patch(
        f"/api/v1/workspaces/{acme_ws['id']}/members/{member_id}",
        headers=owner_headers,
        json={"role": "admin"},
    )
    assert role_update.status_code == 200
    assert role_update.json()["role"] == "admin"


def test_analytics_crm_oauth_and_ai_copilot_workflow(client):
    owner_token = client.post("/api/v1/auth/demo-login").json()["access_token"]
    headers = {"Authorization": f"Bearer {owner_token}"}

    # Create a fresh workspace
    ws = client.post(
        "/api/v1/workspaces",
        headers=headers,
        json={"name": "Vertex SaaS", "industry": "DevTools", "target_mrr": 180000},
    ).json()
    ws_id = ws["id"]

    # Read timeseries, channels, funnel, cohorts
    assert client.get(f"/api/v1/workspaces/{ws_id}/revenue-timeseries", headers=headers).status_code == 200
    assert len(client.get(f"/api/v1/workspaces/{ws_id}/channels", headers=headers).json()) >= 5
    assert len(client.get(f"/api/v1/workspaces/{ws_id}/funnel", headers=headers).json()) >= 5
    assert len(client.get(f"/api/v1/workspaces/{ws_id}/cohorts", headers=headers).json()) >= 5

    # Ingest CSV metrics
    csv_body = "period_date,mrr,new_mrr,expansion_mrr,churned_mrr,customers\n2027-01-01,195000,18000,6500,2100,240\n"
    csv_res = client.post(
        f"/api/v1/workspaces/{ws_id}/metrics/ingest-csv",
        headers=headers,
        files={"file": ("metrics.csv", csv_body.encode("utf-8"), "text/csv")},
    )
    assert csv_res.status_code == 200
    assert csv_res.json()[0]["mrr"] == 195000.0

    # CRM OAuth start -> callback -> sync
    oauth_start = client.post(
        f"/api/v1/workspaces/{ws_id}/integrations/salesforce/oauth/start",
        headers=headers,
    )
    assert oauth_start.status_code == 200
    state = oauth_start.json()["state"]

    oauth_cb = client.post(
        f"/api/v1/workspaces/{ws_id}/integrations/salesforce/oauth/callback",
        headers=headers,
        json={"code": "sandbox_sf_code", "state": state},
    )
    assert oauth_cb.status_code == 200
    integration_id = oauth_cb.json()["id"]

    sync_res = client.post(
        f"/api/v1/workspaces/{ws_id}/integrations/{integration_id}/sync",
        headers=headers,
    )
    assert sync_res.status_code == 200
    assert sync_res.json()["synced_records"] > 0

    # AI Summary + Scored Recommendations + Chat
    summary = client.post(
        f"/api/v1/workspaces/{ws_id}/ai/summary/generate",
        headers=headers,
        json={"focus_area": "revenue"},
    )
    assert summary.status_code == 200
    assert len(summary.json()["key_wins"]) >= 1

    recs = client.post(f"/api/v1/workspaces/{ws_id}/ai/recommendations/generate", headers=headers)
    assert recs.status_code == 200
    rec_list = recs.json()
    assert len(rec_list) >= 3
    assert rec_list[0]["priority_score"] > 0

    patch_rec = client.patch(
        f"/api/v1/workspaces/{ws_id}/ai/recommendations/{rec_list[0]['id']}",
        headers=headers,
        json={"status": "in_progress"},
    )
    assert patch_rec.status_code == 200
    assert patch_rec.json()["status"] == "in_progress"

    chat = client.post(
        f"/api/v1/workspaces/{ws_id}/ai/chat",
        headers=headers,
        json={"message": "Analyze our channel ROI and CAC efficiency"},
    )
    assert chat.status_code == 200
    session_id = chat.json()["session_id"]
    assert "ROI" in chat.json()["assistant_message"]["content"]

    session_detail = client.get(
        f"/api/v1/workspaces/{ws_id}/ai/chat/sessions/{session_id}",
        headers=headers,
    )
    assert session_detail.status_code == 200
    assert len(session_detail.json()["messages"]) == 2

    audit_logs = client.get(f"/api/v1/workspaces/{ws_id}/audit-logs", headers=headers)
    assert audit_logs.status_code == 200
    assert len(audit_logs.json()) >= 3

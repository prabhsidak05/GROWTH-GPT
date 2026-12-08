from datetime import datetime, timezone
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.deps import require_workspace_role
from app.core.security import verify_oauth_state
from app.db.engine import get_db
from app.db.models import CRMIntegration, ChannelMetric
from app.integrations.registry import crm_registry
from app.repositories.analytics_repo import AnalyticsRepository
from app.repositories.integration_repo import IntegrationRepository
from app.repositories.workspace_repo import WorkspaceRepository
from app.schemas.api import IntegrationResponse, OAuthCallbackRequest, OAuthStartResponse

router = APIRouter(prefix="/workspaces/{workspace_id}/integrations", tags=["CRM OAuth Integrations"])


@router.get("/providers")
def list_supported_providers(ctx=Depends(require_workspace_role("viewer"))):
    return crm_registry.list_providers()


@router.get("", response_model=List[IntegrationResponse])
def list_integrations(
    ctx=Depends(require_workspace_role("viewer")),
    db: Session = Depends(get_db),
):
    workspace, _, _ = ctx
    return IntegrationRepository(db).list_for_workspace(workspace.id)


@router.post("/{provider}/oauth/start", response_model=OAuthStartResponse)
def start_oauth(
    provider: str,
    ctx=Depends(require_workspace_role("admin")),
):
    workspace, _, actor = ctx
    try:
        connector = crm_registry.get(provider)
    except KeyError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))

    settings = get_settings()
    redirect_uri = f"{settings.OAUTH_REDIRECT_BASE}/{connector.provider_id}"
    return connector.build_authorization_url(workspace.id, redirect_uri, actor.id)


@router.post("/{provider}/oauth/callback", response_model=IntegrationResponse)
async def oauth_callback(
    provider: str,
    payload: OAuthCallbackRequest,
    ctx=Depends(require_workspace_role("admin")),
    db: Session = Depends(get_db),
):
    workspace, _, actor = ctx
    try:
        connector = crm_registry.get(provider)
    except KeyError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))

    if payload.state:
        try:
            state_data = verify_oauth_state(payload.state)
            if state_data.get("workspace_id") != workspace.id or state_data.get("provider") != connector.provider_id:
                raise ValueError("OAuth state does not match workspace or provider")
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    settings = get_settings()
    redirect_uri = payload.redirect_uri or f"{settings.OAUTH_REDIRECT_BASE}/{connector.provider_id}"
    token_res = await connector.exchange_code(payload.code, redirect_uri, workspace.name)

    repo = IntegrationRepository(db)
    existing = repo.get_by_provider(workspace.id, connector.provider_id)
    now = datetime.now(timezone.utc)

    if existing is not None:
        existing.status = "connected"
        existing.external_account_id = token_res.external_account_id
        existing.external_account_name = token_res.external_account_name
        existing.access_token_masked = token_res.access_token_masked
        existing.refresh_token_present = token_res.refresh_token_present
        existing.scopes = token_res.scopes
        existing.metadata_json = token_res.metadata
        existing.last_synced_at = now
        integration = repo.save(existing)
    else:
        integration = CRMIntegration(
            workspace_id=workspace.id,
            provider=connector.provider_id,
            status="connected",
            external_account_id=token_res.external_account_id,
            external_account_name=token_res.external_account_name,
            access_token_masked=token_res.access_token_masked,
            refresh_token_present=token_res.refresh_token_present,
            scopes=token_res.scopes,
            synced_records=0,
            last_synced_at=now,
            metadata_json=token_res.metadata,
        )
        repo.add(integration)

    WorkspaceRepository(db).record_audit(
        workspace.id,
        actor.id,
        "integration.connected",
        "crm_integration",
        integration.id,
        {"provider": connector.provider_id, "account": token_res.external_account_name},
    )
    return integration


@router.post("/{integration_id}/sync")
async def sync_integration(
    integration_id: str,
    ctx=Depends(require_workspace_role("analyst")),
    db: Session = Depends(get_db),
):
    workspace, _, actor = ctx
    int_repo = IntegrationRepository(db)
    integration = int_repo.get_for_workspace(workspace.id, integration_id)
    if integration is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Integration not found")

    connector = crm_registry.get(integration.provider)
    analytics_repo = AnalyticsRepository(db)
    latest = analytics_repo.get_latest_snapshot(workspace.id)
    current_mrr = latest.mrr if latest else 80000.0

    sync_res = await connector.sync_workspace_data(integration.external_account_name, current_mrr)

    integration.synced_records += sync_res.synced_records
    integration.last_synced_at = datetime.now(timezone.utc)
    int_repo.save(integration)

    if latest is not None:
        latest.pipeline_value = round(latest.pipeline_value + sync_res.pipeline_delta * 0.25, 2)
        latest.new_mrr = round(latest.new_mrr + sync_res.new_mrr_delta, 2)
        latest.mrr = round(latest.mrr + sync_res.new_mrr_delta, 2)
        latest.arr = round(latest.mrr * 12, 2)
        latest.customers += sync_res.new_customers_delta
        latest.new_customers += sync_res.new_customers_delta
        analytics_repo.save(latest)

    for ch in sync_res.channel_updates:
        roi = round(((ch["revenue"] - ch["spend"]) / max(ch["spend"], 1.0)) * 100, 1)
        existing_channels = [c for c in analytics_repo.list_channels(workspace.id) if c.channel_name == ch["channel_name"]]
        if existing_channels:
            target_ch = existing_channels[0]
            target_ch.leads += ch["leads"]
            target_ch.qualified_leads += ch["qualified_leads"]
            target_ch.conversions += ch["conversions"]
            target_ch.revenue = round(target_ch.revenue + ch["revenue"] * 0.15, 2)
            target_ch.roi_pct = round(((target_ch.revenue - target_ch.spend) / max(target_ch.spend, 1.0)) * 100, 1)
            db.add(target_ch)
        else:
            db.add(
                ChannelMetric(
                    workspace_id=workspace.id,
                    channel_name=ch["channel_name"],
                    spend=ch["spend"],
                    leads=ch["leads"],
                    qualified_leads=ch["qualified_leads"],
                    conversions=ch["conversions"],
                    revenue=ch["revenue"],
                    roi_pct=roi,
                    period_label="CRM Sync",
                )
            )
    db.commit()

    WorkspaceRepository(db).record_audit(
        workspace.id,
        actor.id,
        "integration.synced",
        "crm_integration",
        integration.id,
        {"provider": integration.provider, "records": sync_res.synced_records},
    )

    return {
        "integration_id": integration.id,
        "provider": integration.provider,
        "synced_records": sync_res.synced_records,
        "total_synced_records": integration.synced_records,
        "pipeline_delta": sync_res.pipeline_delta,
        "new_mrr_delta": sync_res.new_mrr_delta,
        "summary": sync_res.summary,
        "last_synced_at": integration.last_synced_at,
    }


@router.delete("/{integration_id}", status_code=status.HTTP_204_NO_CONTENT)
def disconnect_integration(
    integration_id: str,
    ctx=Depends(require_workspace_role("admin")),
    db: Session = Depends(get_db),
):
    workspace, _, actor = ctx
    repo = IntegrationRepository(db)
    integration = repo.get_for_workspace(workspace.id, integration_id)
    if integration is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Integration not found")

    provider = integration.provider
    repo.delete(integration)
    WorkspaceRepository(db).record_audit(
        workspace.id,
        actor.id,
        "integration.disconnected",
        "crm_integration",
        integration_id,
        {"provider": provider},
    )

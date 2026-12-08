from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.deps import require_workspace_role
from app.db.engine import detect_dialect_info, get_db
from app.repositories.workspace_repo import WorkspaceRepository
from app.schemas.api import AuditLogResponse
from app.services.supabase_adapter import supabase_adapter

router = APIRouter(tags=["System & Governance"])


@router.get("/health")
def health_check(db: Session = Depends(get_db)):
    settings = get_settings()
    db_info = detect_dialect_info(db)
    return {
        "status": "healthy" if db_info["healthy"] else "degraded",
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "database": db_info,
        "supabase": supabase_adapter.status(),
        "openai_configured": bool(settings.OPENAI_API_KEY),
        "google_oauth_configured": bool(settings.GOOGLE_CLIENT_ID and settings.GOOGLE_CLIENT_SECRET),
    }


@router.get("/system/architecture")
def system_architecture(db: Session = Depends(get_db)):
    settings = get_settings()
    return {
        "database": detect_dialect_info(db),
        "supabase": supabase_adapter.status(),
        "ai_engine": {
            "provider": "openai" if settings.OPENAI_API_KEY else "growthgpt-analytical-v1",
            "model": settings.OPENAI_MODEL if settings.OPENAI_API_KEY else "growthgpt-analytical-v1",
            "openai_live": bool(settings.OPENAI_API_KEY),
        },
        "auth_providers": ["jwt", "google_oauth2"],
        "rbac_roles": ["owner", "admin", "analyst", "viewer"],
        "crm_connectors": ["salesforce", "hubspot"],
    }


@router.get("/workspaces/{workspace_id}/audit-logs", response_model=List[AuditLogResponse])
def get_audit_logs(
    ctx=Depends(require_workspace_role("admin")),
    db: Session = Depends(get_db),
):
    workspace, _, _ = ctx
    return WorkspaceRepository(db).list_audit_logs(workspace.id, limit=50)

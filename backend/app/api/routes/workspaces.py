import re
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_workspace_role
from app.core.security import hash_password
from app.db.engine import get_db
from app.db.models import User, Workspace
from app.db.seed import seed_workspace_metrics
from app.repositories.auth_repo import UserRepository
from app.repositories.workspace_repo import WorkspaceRepository
from app.schemas.api import (
    MemberInviteRequest,
    MemberResponse,
    MemberRoleUpdateRequest,
    WorkspaceCreateRequest,
    WorkspaceResponse,
    WorkspaceUpdateRequest,
)

router = APIRouter(prefix="/workspaces", tags=["Workspaces & RBAC"])


def _slugify(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return slug or "workspace"


def _to_ws_response(ws: Workspace, role: str) -> WorkspaceResponse:
    return WorkspaceResponse(
        id=ws.id,
        name=ws.name,
        slug=ws.slug,
        industry=ws.industry,
        plan_tier=ws.plan_tier,
        currency=ws.currency,
        target_mrr=ws.target_mrr,
        role=role,
        created_at=ws.created_at,
    )


@router.get("", response_model=List[WorkspaceResponse])
def list_workspaces(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = WorkspaceRepository(db).list_user_workspaces(current_user.id)
    return [_to_ws_response(ws, role) for ws, role in rows]


@router.post("", response_model=WorkspaceResponse, status_code=status.HTTP_201_CREATED)
def create_workspace(
    payload: WorkspaceCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ws_repo = WorkspaceRepository(db)
    base_slug = _slugify(payload.name)
    slug = base_slug
    counter = 1
    while ws_repo.get_by_slug(slug) is not None:
        counter += 1
        slug = f"{base_slug}-{counter}"

    workspace = Workspace(
        name=payload.name.strip(),
        slug=slug,
        industry=payload.industry,
        plan_tier=payload.plan_tier,
        currency=payload.currency,
        target_mrr=payload.target_mrr,
    )
    ws_repo.add(workspace)
    ws_repo.add_member(workspace.id, current_user.id, role="owner")
    seed_workspace_metrics(db, workspace, scale=0.65)
    db.commit()
    ws_repo.record_audit(
        workspace.id, current_user.id, "workspace.created", "workspace", workspace.id, {"name": workspace.name}
    )
    return _to_ws_response(workspace, "owner")


@router.get("/{workspace_id}", response_model=WorkspaceResponse)
def get_workspace(ctx=Depends(require_workspace_role("viewer"))):
    workspace, membership, _ = ctx
    return _to_ws_response(workspace, membership.role)


@router.patch("/{workspace_id}", response_model=WorkspaceResponse)
def update_workspace(
    payload: WorkspaceUpdateRequest,
    ctx=Depends(require_workspace_role("admin")),
    db: Session = Depends(get_db),
):
    workspace, membership, user = ctx
    ws_repo = WorkspaceRepository(db)
    if payload.name is not None:
        workspace.name = payload.name.strip()
    if payload.industry is not None:
        workspace.industry = payload.industry.strip()
    if payload.plan_tier is not None:
        workspace.plan_tier = payload.plan_tier.strip()
    if payload.target_mrr is not None:
        workspace.target_mrr = payload.target_mrr

    ws_repo.save(workspace)
    ws_repo.record_audit(
        workspace.id, user.id, "workspace.updated", "workspace", workspace.id, payload.model_dump(exclude_none=True)
    )
    return _to_ws_response(workspace, membership.role)


@router.get("/{workspace_id}/members", response_model=List[MemberResponse])
def list_members(
    ctx=Depends(require_workspace_role("viewer")),
    db: Session = Depends(get_db),
):
    workspace, _, _ = ctx
    members = WorkspaceRepository(db).list_members(workspace.id)
    return [
        MemberResponse(
            id=m.id,
            user_id=m.user_id,
            email=m.user.email,
            full_name=m.user.full_name,
            role=m.role,
            joined_at=m.joined_at,
        )
        for m in members
    ]


@router.post("/{workspace_id}/members", response_model=MemberResponse, status_code=status.HTTP_201_CREATED)
def invite_member(
    payload: MemberInviteRequest,
    ctx=Depends(require_workspace_role("admin")),
    db: Session = Depends(get_db),
):
    workspace, _, actor = ctx
    user_repo = UserRepository(db)
    ws_repo = WorkspaceRepository(db)

    target_user = user_repo.get_by_email(payload.email)
    if target_user is None:
        target_user = User(
            email=payload.email.lower().strip(),
            full_name=(payload.full_name or payload.email.split("@")[0].title()).strip(),
            password_hash=hash_password("TempInvite2026!"),
            auth_provider="invite",
        )
        user_repo.add(target_user)

    if ws_repo.get_membership(workspace.id, target_user.id) is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="User is already a workspace member")

    member = ws_repo.add_member(workspace.id, target_user.id, role=payload.role)
    ws_repo.record_audit(
        workspace.id,
        actor.id,
        "member.invited",
        "workspace_member",
        member.id,
        {"email": target_user.email, "role": payload.role},
    )
    return MemberResponse(
        id=member.id,
        user_id=target_user.id,
        email=target_user.email,
        full_name=target_user.full_name,
        role=member.role,
        joined_at=member.joined_at,
    )


@router.patch("/{workspace_id}/members/{member_id}", response_model=MemberResponse)
def update_member_role(
    member_id: str,
    payload: MemberRoleUpdateRequest,
    ctx=Depends(require_workspace_role("admin")),
    db: Session = Depends(get_db),
):
    workspace, actor_membership, actor = ctx
    ws_repo = WorkspaceRepository(db)
    target = ws_repo.get_member_by_id(workspace.id, member_id)
    if target is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workspace member not found")

    if target.role == "owner" and actor_membership.role != "owner":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only owners can modify an owner role")

    target.role = payload.role
    db.commit()
    db.refresh(target)
    ws_repo.record_audit(
        workspace.id,
        actor.id,
        "member.role_updated",
        "workspace_member",
        target.id,
        {"email": target.user.email, "new_role": payload.role},
    )
    return MemberResponse(
        id=target.id,
        user_id=target.user_id,
        email=target.user.email,
        full_name=target.user.full_name,
        role=target.role,
        joined_at=target.joined_at,
    )


@router.delete("/{workspace_id}/members/{member_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_member(
    member_id: str,
    ctx=Depends(require_workspace_role("admin")),
    db: Session = Depends(get_db),
):
    workspace, _, actor = ctx
    ws_repo = WorkspaceRepository(db)
    target = ws_repo.get_member_by_id(workspace.id, member_id)
    if target is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workspace member not found")
    if target.role == "owner":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot remove workspace owner")

    email = target.user.email
    db.delete(target)
    db.commit()
    ws_repo.record_audit(
        workspace.id,
        actor.id,
        "member.removed",
        "workspace_member",
        member_id,
        {"email": email},
    )

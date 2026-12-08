import re
from urllib.parse import urlencode

import httpx
import jwt
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.deps import get_current_user
from app.core.security import (
    create_token,
    decode_token,
    hash_password,
    sign_oauth_state,
    verify_oauth_state,
    verify_password,
)
from app.db.engine import get_db
from app.db.models import User, Workspace
from app.db.seed import seed_workspace_metrics
from app.repositories.auth_repo import UserRepository
from app.repositories.workspace_repo import WorkspaceRepository
from app.schemas.api import (
    GoogleOAuthCallbackRequest,
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
    TokenPairResponse,
    UserResponse,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _issue_tokens(user: User) -> TokenPairResponse:
    access = create_token(subject=user.id, token_type="access", extra_claims={"email": user.email})
    refresh = create_token(subject=user.id, token_type="refresh")
    return TokenPairResponse(
        access_token=access,
        refresh_token=refresh,
        user=UserResponse.model_validate(user),
    )


def _slugify(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return slug or "workspace"


@router.post("/register", response_model=TokenPairResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    user_repo = UserRepository(db)
    ws_repo = WorkspaceRepository(db)

    if user_repo.get_by_email(payload.email):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email is already registered")

    user = User(
        email=payload.email.lower().strip(),
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
        auth_provider="email",
    )
    user_repo.add(user)

    ws_name = (payload.workspace_name or f"{payload.full_name.split()[0]}'s Workspace").strip()
    base_slug = _slugify(ws_name)
    slug = base_slug
    counter = 1
    while ws_repo.get_by_slug(slug) is not None:
        counter += 1
        slug = f"{base_slug}-{counter}"

    workspace = Workspace(name=ws_name, slug=slug, industry="B2B SaaS", plan_tier="growth")
    ws_repo.add(workspace)
    ws_repo.add_member(workspace.id, user.id, role="owner")
    seed_workspace_metrics(db, workspace, scale=0.75)
    db.commit()
    ws_repo.record_audit(workspace.id, user.id, "user.registered", "workspace", workspace.id)

    return _issue_tokens(user)


@router.post("/login", response_model=TokenPairResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = UserRepository(db).get_by_email(payload.email)
    if user is None or not user.password_hash or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
    return _issue_tokens(user)


@router.post("/demo-login", response_model=TokenPairResponse)
def demo_login(db: Session = Depends(get_db)):
    """Instant sandbox login as the seeded Acme Cloud AI workspace owner."""
    user = UserRepository(db).get_by_email("alex@growthgpt.io")
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Demo user not seeded")
    return _issue_tokens(user)


@router.post("/refresh", response_model=TokenPairResponse)
def refresh_token(payload: RefreshRequest, db: Session = Depends(get_db)):
    try:
        claims = decode_token(payload.refresh_token)
    except jwt.PyJWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token")

    if claims.get("type") != "refresh":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token type")

    user = UserRepository(db).get(claims.get("sub", ""))
    if user is None or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    return _issue_tokens(user)


@router.get("/me", response_model=UserResponse)
def me(current_user: User = Depends(get_current_user)):
    return UserResponse.model_validate(current_user)


@router.get("/google/url")
def google_oauth_url():
    settings = get_settings()
    state = sign_oauth_state({"provider": "google"})
    live = bool(settings.GOOGLE_CLIENT_ID and settings.GOOGLE_CLIENT_SECRET)
    params = {
        "client_id": settings.GOOGLE_CLIENT_ID or "growthgpt-google-sandbox-client",
        "redirect_uri": settings.GOOGLE_REDIRECT_URI,
        "response_type": "code",
        "scope": "openid email profile",
        "access_type": "offline",
        "state": state,
    }
    return {
        "authorization_url": f"https://accounts.google.com/o/oauth2/v2/auth?{urlencode(params)}",
        "state": state,
        "mode": "live" if live else "sandbox",
    }


@router.post("/google/callback", response_model=TokenPairResponse)
async def google_oauth_callback(payload: GoogleOAuthCallbackRequest, db: Session = Depends(get_db)):
    settings = get_settings()
    if payload.state:
        try:
            state_data = verify_oauth_state(payload.state)
            if state_data.get("provider") != "google":
                raise ValueError("Provider mismatch")
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    email = str(payload.email) if payload.email else "founder@google-workspace.demo"
    full_name = payload.full_name or "Google Workspace Founder"
    google_sub = f"google-sbx-{email}"
    avatar_url = None

    if settings.GOOGLE_CLIENT_ID and settings.GOOGLE_CLIENT_SECRET and not payload.code.startswith("sandbox_"):
        async with httpx.AsyncClient(timeout=15.0) as client:
            token_resp = await client.post(
                "https://oauth2.googleapis.com/token",
                data={
                    "code": payload.code,
                    "client_id": settings.GOOGLE_CLIENT_ID,
                    "client_secret": settings.GOOGLE_CLIENT_SECRET,
                    "redirect_uri": settings.GOOGLE_REDIRECT_URI,
                    "grant_type": "authorization_code",
                },
            )
            if token_resp.status_code != 200:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Google token exchange failed")
            access_tok = token_resp.json().get("access_token")
            profile_resp = await client.get(
                "https://www.googleapis.com/oauth2/v3/userinfo",
                headers={"Authorization": f"Bearer {access_tok}"},
            )
            if profile_resp.status_code != 200:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Google userinfo lookup failed")
            info = profile_resp.json()
            email = info["email"]
            full_name = info.get("name", email.split("@")[0])
            google_sub = info["sub"]
            avatar_url = info.get("picture")

    user_repo = UserRepository(db)
    ws_repo = WorkspaceRepository(db)
    user = user_repo.get_by_google_sub(google_sub) or user_repo.get_by_email(email)

    if user is None:
        user = User(
            email=email.lower().strip(),
            full_name=full_name,
            google_sub=google_sub,
            avatar_url=avatar_url,
            auth_provider="google",
        )
        user_repo.add(user)

        ws_name = f"{full_name.split()[0]}'s Growth Studio"
        base_slug = _slugify(ws_name)
        slug = base_slug
        counter = 1
        while ws_repo.get_by_slug(slug) is not None:
            counter += 1
            slug = f"{base_slug}-{counter}"
        workspace = Workspace(name=ws_name, slug=slug, industry="B2B SaaS", plan_tier="growth")
        ws_repo.add(workspace)
        ws_repo.add_member(workspace.id, user.id, role="owner")
        seed_workspace_metrics(db, workspace, scale=0.8)
        db.commit()
    else:
        if not user.google_sub:
            user.google_sub = google_sub
            user_repo.save(user)

    return _issue_tokens(user)

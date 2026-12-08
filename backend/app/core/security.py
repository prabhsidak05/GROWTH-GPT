from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional
import base64
import hashlib
import hmac
import json

import jwt
from passlib.context import CryptContext

from app.core.config import get_settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def create_token(
    subject: str,
    token_type: str = "access",
    expires_delta: Optional[timedelta] = None,
    extra_claims: Optional[Dict[str, Any]] = None,
) -> str:
    settings = get_settings()
    now = datetime.now(timezone.utc)
    if expires_delta is None:
        if token_type == "refresh":
            expires_delta = timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
        else:
            expires_delta = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)

    payload: Dict[str, Any] = {
        "sub": subject,
        "type": token_type,
        "iat": now,
        "exp": now + expires_delta,
    }
    if extra_claims:
        payload.update(extra_claims)
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_token(token: str) -> Dict[str, Any]:
    settings = get_settings()
    return jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])


def sign_oauth_state(payload: Dict[str, Any]) -> str:
    """Create an HMAC-signed OAuth state token for CSRF protection."""
    settings = get_settings()
    body = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    b64_body = base64.urlsafe_b64encode(body).decode("ascii").rstrip("=")
    sig = hmac.new(
        settings.JWT_SECRET_KEY.encode("utf-8"),
        b64_body.encode("ascii"),
        hashlib.sha256,
    ).hexdigest()
    return f"{b64_body}.{sig}"


def verify_oauth_state(state: str) -> Dict[str, Any]:
    """Verify an HMAC-signed OAuth state token and return its payload."""
    settings = get_settings()
    if "." not in state:
        raise ValueError("Malformed OAuth state")
    b64_body, sig = state.rsplit(".", 1)
    expected = hmac.new(
        settings.JWT_SECRET_KEY.encode("utf-8"),
        b64_body.encode("ascii"),
        hashlib.sha256,
    ).hexdigest()
    if not hmac.compare_digest(sig, expected):
        raise ValueError("Invalid OAuth state signature")
    padded = b64_body + "=" * (-len(b64_body) % 4)
    return json.loads(base64.urlsafe_b64decode(padded.encode("ascii")).decode("utf-8"))

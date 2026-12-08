from typing import Any, Dict, Optional
from app.core.config import get_settings


class SupabaseAdapter:
    """Optional Supabase SDK adapter for hybrid Postgres + Supabase deployments."""

    def __init__(self) -> None:
        settings = get_settings()
        self.url = settings.SUPABASE_URL
        self.key = settings.SUPABASE_SERVICE_ROLE_KEY or settings.SUPABASE_ANON_KEY

    @property
    def is_configured(self) -> bool:
        return bool(self.url and self.key)

    def get_client(self) -> Optional[Any]:
        if not self.is_configured:
            return None
        from supabase import create_client
        return create_client(self.url, self.key)

    def status(self) -> Dict[str, Any]:
        return {
            "configured": self.is_configured,
            "url": self.url if self.is_configured else None,
            "mode": "supabase-postgres+sdk" if self.is_configured else "sqlalchemy-portable",
        }


supabase_adapter = SupabaseAdapter()

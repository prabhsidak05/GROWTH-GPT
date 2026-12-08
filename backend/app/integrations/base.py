from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Dict, List
from urllib.parse import urlencode

from app.core.security import sign_oauth_state


@dataclass
class OAuthTokenResult:
    external_account_id: str
    external_account_name: str
    access_token_masked: str
    refresh_token_present: bool
    scopes: List[str]
    metadata: Dict[str, Any]


@dataclass
class CRMSyncResult:
    synced_records: int
    pipeline_delta: float
    new_mrr_delta: float
    new_customers_delta: int
    summary: str
    channel_updates: List[Dict[str, Any]]


class BaseCRMConnector(ABC):
    """Abstract base class for pluggable OAuth CRM connectors."""

    provider_id: str
    display_name: str
    category: str = "CRM"
    description: str
    auth_base_url: str
    token_url: str
    default_scopes: List[str]

    @abstractmethod
    def is_live_oauth_configured(self) -> bool:
        """Return True if live client_id/client_secret are configured."""

    @abstractmethod
    def get_client_id(self) -> str:
        """Return configured OAuth client ID or sandbox placeholder."""

    def build_authorization_url(self, workspace_id: str, redirect_uri: str, user_id: str) -> Dict[str, Any]:
        state = sign_oauth_state(
            {
                "workspace_id": workspace_id,
                "provider": self.provider_id,
                "user_id": user_id,
            }
        )
        live = self.is_live_oauth_configured()
        params = {
            "client_id": self.get_client_id(),
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "scope": " ".join(self.default_scopes),
            "state": state,
        }
        auth_url = f"{self.auth_base_url}?{urlencode(params)}"
        return {
            "provider": self.provider_id,
            "authorization_url": auth_url,
            "state": state,
            "mode": "live" if live else "sandbox",
            "scopes": self.default_scopes,
        }

    @abstractmethod
    async def exchange_code(self, code: str, redirect_uri: str, workspace_name: str) -> OAuthTokenResult:
        """Exchange OAuth authorization code for account metadata and tokens."""

    @abstractmethod
    async def sync_workspace_data(self, external_account_name: str, current_mrr: float) -> CRMSyncResult:
        """Fetch latest deals/opportunities from the CRM and compute revenue deltas."""

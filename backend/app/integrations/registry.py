from typing import Dict, List
from app.integrations.base import BaseCRMConnector
from app.integrations.hubspot import HubSpotConnector
from app.integrations.salesforce import SalesforceConnector


class CRMRegistry:
    """Registry for extensible OAuth CRM connectors."""

    def __init__(self) -> None:
        self._connectors: Dict[str, BaseCRMConnector] = {}
        self.register(SalesforceConnector())
        self.register(HubSpotConnector())

    def register(self, connector: BaseCRMConnector) -> None:
        self._connectors[connector.provider_id.lower()] = connector

    def get(self, provider: str) -> BaseCRMConnector:
        key = provider.lower().strip()
        if key not in self._connectors:
            raise KeyError(f"Unsupported CRM provider: {provider}")
        return self._connectors[key]

    def list_providers(self) -> List[Dict]:
        return [
            {
                "provider": c.provider_id,
                "display_name": c.display_name,
                "category": c.category,
                "description": c.description,
                "default_scopes": c.default_scopes,
                "oauth_mode": "live" if c.is_live_oauth_configured() else "sandbox",
            }
            for c in self._connectors.values()
        ]


crm_registry = CRMRegistry()

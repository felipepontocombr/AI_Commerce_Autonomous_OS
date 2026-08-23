from typing import Any

from app.connectors.credentials import CredentialReferenceResolver
from app.connectors.marketplaces.base import MarketplacePerformanceConnector


class ApiMarketplacePerformanceConnector(MarketplacePerformanceConnector):
    """Contract-ready placeholder for authenticated marketplace APIs.

    Accounts may be configured safely with a credential reference, while live
    HTTP implementations are added marketplace by marketplace in later stages.
    """

    connector_type = "api"

    def __init__(self):
        self.credential_resolver = CredentialReferenceResolver()

    def collect(
        self,
        account: dict[str, Any],
        cursor_state: dict[str, Any],
        limit: int,
    ) -> dict[str, Any]:
        self.credential_resolver.resolve(account.get("credential_reference"))
        error = RuntimeError(
            "Connector API ainda não possui implementação HTTP para "
            f"{account['marketplace']}"
        )
        error.code = "API_CONNECTOR_NOT_IMPLEMENTED"
        raise error

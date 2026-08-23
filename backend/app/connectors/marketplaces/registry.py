from app.connectors.marketplaces.api_stub_connector import (
    ApiMarketplacePerformanceConnector,
)
from app.connectors.marketplaces.mock_connector import (
    MockMarketplacePerformanceConnector,
)


class MarketplaceConnectorRegistry:
    SUPPORTED_MARKETPLACES = (
        "mercado_livre",
        "amazon",
        "tiktok_shop",
        "shopee",
        "shopify",
    )

    def __init__(self):
        self._connectors = {}
        for marketplace in self.SUPPORTED_MARKETPLACES:
            self._connectors[(marketplace, "mock")] = (
                MockMarketplacePerformanceConnector()
            )
            self._connectors[(marketplace, "api")] = (
                ApiMarketplacePerformanceConnector()
            )

    def get(self, marketplace: str, connector_type: str):
        marketplace_key = str(marketplace).strip().lower()
        connector_key = str(connector_type).strip().lower()
        connector = self._connectors.get(
            (marketplace_key, connector_key)
        )
        if connector is None:
            raise ValueError(
                "Connector não disponível para "
                f"{marketplace_key}/{connector_key}"
            )
        return connector

    def supported(self):
        return {
            "marketplaces": list(self.SUPPORTED_MARKETPLACES),
            "connector_types": ["mock", "api"],
            "api_connectors": {
                marketplace: "contract_ready_http_pending"
                for marketplace in self.SUPPORTED_MARKETPLACES
            },
        }

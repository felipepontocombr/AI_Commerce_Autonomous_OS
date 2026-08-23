from abc import ABC
from abc import abstractmethod
from typing import Any


class MarketplacePerformanceConnector(ABC):
    """Contract used by performance synchronization connectors."""

    connector_type = "unknown"

    @abstractmethod
    def collect(
        self,
        account: dict[str, Any],
        cursor_state: dict[str, Any],
        limit: int,
    ) -> dict[str, Any]:
        """Return deterministic events and the next cursor state."""

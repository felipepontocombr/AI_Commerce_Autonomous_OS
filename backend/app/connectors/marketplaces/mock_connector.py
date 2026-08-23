from __future__ import annotations

from copy import deepcopy
from typing import Any

from app.connectors.marketplaces.base import MarketplacePerformanceConnector


class MockMarketplacePerformanceConnector(MarketplacePerformanceConnector):
    """Deterministic connector used before external API credentials exist.

    Snapshots are read from ``settings.mock_snapshots``. The cursor is an
    offset, making retries deterministic and allowing the ingestion layer to
    provide the authoritative deduplication behavior.
    """

    connector_type = "mock"

    def collect(
        self,
        account: dict[str, Any],
        cursor_state: dict[str, Any],
        limit: int,
    ) -> dict[str, Any]:
        settings = account.get("settings") or {}
        snapshots = settings.get("mock_snapshots") or []
        if not isinstance(snapshots, list):
            raise ValueError("settings.mock_snapshots deve ser uma lista")

        offset = int((cursor_state or {}).get("offset") or 0)
        selected = snapshots[offset : offset + limit]
        events = []

        for relative_index, raw_snapshot in enumerate(selected):
            if not isinstance(raw_snapshot, dict):
                raise ValueError("Cada mock snapshot deve ser um objeto JSON")

            snapshot = deepcopy(raw_snapshot)
            absolute_index = offset + relative_index
            snapshot_version = int(
                snapshot.get("snapshot_version") or absolute_index + 1
            )
            external_event_id = snapshot.get("external_event_id") or (
                f"connector:{account['account_id']}:snapshot:{snapshot_version}"
            )

            events.append(
                {
                    **snapshot,
                    "external_event_id": external_event_id,
                    "source": f"{account['marketplace']}_connector",
                    "source_account": (
                        account.get("external_account_id")
                        or account["account_id"]
                    ),
                    "marketplace": account["marketplace"],
                    "snapshot_version": snapshot_version,
                    "event_occurred_at": snapshot.get("event_occurred_at"),
                    "metadata": {
                        **(snapshot.get("metadata") or {}),
                        "connector_account_id": account["account_id"],
                        "connector_type": self.connector_type,
                        "simulated": True,
                    },
                }
            )

        next_offset = offset + len(selected)
        return {
            "events": events,
            "cursor_before": {"offset": offset},
            "cursor_after": {"offset": next_offset},
            "cursor_value": str(next_offset),
            "request_count": 1,
            "has_more": next_offset < len(snapshots),
            "connector_metadata": {
                "total_snapshots": len(snapshots),
                "selected": len(selected),
            },
        }

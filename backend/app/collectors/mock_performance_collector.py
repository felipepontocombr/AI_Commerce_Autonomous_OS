from __future__ import annotations


class MockPerformanceCollector:
    """Build deterministic marketplace snapshots for integration testing.

    The collector must not inject volatile timestamps before ingestion because
    payload hashing is used to distinguish exact retries from payload changes.
    When the source does not provide ``event_occurred_at``, the value remains
    ``None`` and the ingestion layer records its own received/processed times.
    """

    source = "mock_collector"

    def build_event(self, payload: dict) -> dict:
        sku = str(payload["sku"]).strip()
        marketplace = str(payload["marketplace"]).strip().lower()
        snapshot_version = int(payload.get("snapshot_version") or 1)
        external_event_id = payload.get("external_event_id") or (
            f"mock:{sku}:{marketplace}:snapshot:{snapshot_version}"
        )
        return {
            **payload,
            "external_event_id": external_event_id,
            "source": self.source,
            "sku": sku,
            "marketplace": marketplace,
            "snapshot_version": snapshot_version,
            "event_occurred_at": payload.get("event_occurred_at"),
            "metadata": {
                **(payload.get("metadata") or {}),
                "collector": self.source,
                "simulated": True,
            },
        }

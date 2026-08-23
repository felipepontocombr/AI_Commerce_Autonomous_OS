from app.services.marketplace_connector_service import MarketplaceSyncService


class MarketplaceSyncWorker:
    def __init__(self, service: MarketplaceSyncService | None = None):
        self.service = service or MarketplaceSyncService()

    def process_due(self):
        return self.service.sync_due(
            dry_run=False,
            limit_per_account=100,
            max_accounts=50,
            trigger_source="scheduler",
        )

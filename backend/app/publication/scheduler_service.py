from datetime import datetime

from app.publication.scheduler_worker import SchedulerWorker
from app.workers.marketplace_sync_worker import MarketplaceSyncWorker


worker = SchedulerWorker()
marketplace_sync_worker = MarketplaceSyncWorker()


class SchedulerService:
    def run_once(self):
        started_at = datetime.utcnow().isoformat()
        publication_result = worker.process_pending()
        connector_result = marketplace_sync_worker.process_due()
        return {
            "status": "scheduler_completed",
            "started_at": started_at,
            "executions": publication_result,
            "marketplace_sync": connector_result,
            "finished_at": datetime.utcnow().isoformat(),
        }

    def health(self):
        return {
            "service": "scheduler",
            "status": "running",
            "marketplace_connector_sync": "enabled",
            "checked_at": datetime.utcnow().isoformat(),
        }

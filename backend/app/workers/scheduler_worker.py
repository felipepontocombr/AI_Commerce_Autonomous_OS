from datetime import datetime

from app.publication.queue_engine import PublicationQueueEngine
from app.publication.execution_manager import PublicationExecutionManager
from app.tenancy.scope import activate_tenant_scope
from app.tenancy.scope import current_organization_id
from app.tenancy.scope import reset_tenant_scope
from app.tenancy.scope import tenant_isolation_enabled


queue_engine = PublicationQueueEngine()
execution_manager = PublicationExecutionManager()


class SchedulerWorker:
    def _process_item(self, item, now):
        scheduled_time = item.get("scheduled_at")
        if isinstance(scheduled_time, str):
            scheduled_time = datetime.fromisoformat(scheduled_time)
        if scheduled_time is None or now < scheduled_time:
            return None
        result = execution_manager.execute(item, {})
        return {
            "sku": item.get("sku"),
            "organization_id": item.get("organization_id"),
            "result": result,
        }

    def process(self):
        pending_items = queue_engine.get_pending()
        if not pending_items:
            return {"status": "idle", "processed": 0}

        now = datetime.utcnow()
        results = []
        skipped_unowned = []

        if tenant_isolation_enabled() and current_organization_id() is None:
            for item in pending_items:
                organization_id = item.get("organization_id")
                if not organization_id:
                    skipped_unowned.append(item.get("id"))
                    continue
                token = activate_tenant_scope(organization_id)
                try:
                    result = self._process_item(item, now)
                    if result is not None:
                        results.append(result)
                finally:
                    reset_tenant_scope(token)
        else:
            for item in pending_items:
                result = self._process_item(item, now)
                if result is not None:
                    results.append(result)

        return {
            "status": "scheduler_executed",
            "processed": len(results),
            "skipped_unowned": skipped_unowned,
            "results": results,
        }

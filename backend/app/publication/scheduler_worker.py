from datetime import datetime

from app.publication.queue_engine import PublicationQueueEngine
from app.publication.execution_manager import PublicationExecutionManager
from app.services.execution_history_service import ExecutionHistoryService
from app.tenancy.scope import activate_tenant_scope
from app.tenancy.scope import current_organization_id
from app.tenancy.scope import reset_tenant_scope
from app.tenancy.scope import tenant_isolation_enabled


queue_engine = PublicationQueueEngine()
execution_manager = PublicationExecutionManager()
execution_history = ExecutionHistoryService()


class SchedulerWorker:
    def __init__(self):
        self.running = False

    def start(self):
        self.running = True

    def stop(self):
        self.running = False

    def _process_item(self, item, now):
        status = item.get("status")
        if status != "WAITING_SCHEDULE":
            return None

        raw_scheduled_at = item.get("scheduled_at")
        scheduled_at = (
            datetime.fromisoformat(raw_scheduled_at)
            if isinstance(raw_scheduled_at, str)
            else raw_scheduled_at
        )
        if scheduled_at is None or scheduled_at > now:
            return None

        sku = item.get("sku")
        queue_id = item.get("id")
        try:
            queue_engine.prepare_execution(sku, queue_id=queue_id)
            queue_engine.mark_executing(sku, queue_id=queue_id)
            result = execution_manager.execute(
                item,
                item.get("metadata_json", {}).get("strategy", {}),
            )
            queue_engine.mark_published(sku, queue_id=queue_id)
            history_result = execution_history.register(result)
            return {
                "sku": sku,
                "organization_id": item.get("organization_id"),
                "status": "PUBLISHED",
                "executed_at": datetime.utcnow().isoformat(),
                "history": history_result,
                "result": result,
            }
        except Exception as error:
            queue_engine.mark_failed(sku, queue_id=queue_id)
            return {
                "sku": sku,
                "organization_id": item.get("organization_id"),
                "status": "FAILED",
                "error": str(error),
            }

    def process_pending(self):
        pending_items = queue_engine.get_pending()
        now = datetime.utcnow()
        results = []

        if tenant_isolation_enabled() and current_organization_id() is None:
            for item in pending_items:
                organization_id = item.get("organization_id")
                if not organization_id:
                    results.append(
                        {
                            "sku": item.get("sku"),
                            "organization_id": None,
                            "status": "SKIPPED_UNOWNED_TENANT",
                        }
                    )
                    continue
                token = activate_tenant_scope(organization_id)
                try:
                    result = self._process_item(item, now)
                    if result is not None:
                        results.append(result)
                finally:
                    reset_tenant_scope(token)
            return results

        for item in pending_items:
            result = self._process_item(item, now)
            if result is not None:
                results.append(result)
        return results

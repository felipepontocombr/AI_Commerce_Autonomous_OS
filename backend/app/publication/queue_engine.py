from datetime import datetime

from app.publication.delay_allocator import DelayAllocator
from app.publication.execution_clock import ExecutionClock
from app.repositories.publication_repository import PublicationRepository


delay_allocator = DelayAllocator()
execution_clock = ExecutionClock()
publication_repository = PublicationRepository()


class PublicationQueueEngine:
    def add_to_queue(self, product):
        workflow_run_id = product.get("workflow_run_id")

        if workflow_run_id:
            existing_run = publication_repository.find_by_workflow_run_id(
                workflow_run_id
            )
            if existing_run:
                existing_run["idempotent_replay"] = True
                return existing_run
        else:
            for item in publication_repository.history():
                if item.get("sku") == product.get("sku"):
                    return {
                        "error": "Produto já existente na fila",
                        "sku": product.get("sku"),
                    }

        position = publication_repository.next_position()
        delay = delay_allocator.allocate(position)

        item = {
            "sku": product.get("sku"),
            "title": product.get("title"),
            "status": "WAITING_SCHEDULE",
            "priority": 5,
            "strategy": product.get("strategy", {}),
            "creative_intelligence": product.get(
                "creative_intelligence", {}
            ),
            "creative_execution": product.get("creative_execution", {}),
            "workflow_run_id": workflow_run_id,
            "product_version": product.get("product_version"),
            "queue_position": position,
            "delay_minutes": delay.get("delay_minutes"),
            "scheduled_at": execution_clock.calculate_execution_time(
                delay.get("delay_minutes")
            ),
            "created_at": datetime.utcnow().isoformat(),
        }
        return publication_repository.create(item)

    def get_pending(self):
        return publication_repository.pending()

    def prepare_execution(self, sku, queue_id=None):
        return publication_repository.update_status(
            sku, "READY_FOR_EXECUTION", queue_id=queue_id
        )

    def mark_executing(self, sku, queue_id=None):
        return publication_repository.update_status(
            sku, "EXECUTING", queue_id=queue_id
        )

    def mark_published(self, sku, queue_id=None):
        return publication_repository.update_status(
            sku, "PUBLISHED", queue_id=queue_id
        )

    def mark_failed(self, sku, queue_id=None):
        return publication_repository.update_status(
            sku, "FAILED", queue_id=queue_id
        )

    def get_status(self, sku):
        matching = [
            item
            for item in publication_repository.history()
            if item.get("sku") == sku
        ]
        return matching[-1] if matching else None

    def history(self):
        return publication_repository.history()

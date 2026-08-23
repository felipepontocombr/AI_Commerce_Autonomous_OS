from datetime import datetime

from app.repositories.execution_repository import ExecutionRepository


repository = ExecutionRepository()


class ExecutionHistoryService:
    def register(self, publication_result):
        marketplaces = publication_result.get("marketplaces", [])
        executions = []

        for marketplace in marketplaces:
            execution = {
                "sku": publication_result.get("sku"),
                "marketplace": marketplace,
                "status": publication_result.get("status"),
                "execution_time": publication_result.get(
                    "executed_at", datetime.utcnow().isoformat()
                ),
                "workflow_run_id": publication_result.get(
                    "workflow_run_id"
                ),
                "publication_queue_id": publication_result.get(
                    "publication_queue_id"
                ),
                "product_version": publication_result.get(
                    "product_version"
                ),
                "creative_execution": publication_result.get(
                    "creative_execution", {}
                ),
                "creative_intelligence": publication_result.get(
                    "creative_intelligence", {}
                ),
            }
            executions.append(repository.create(execution))

        return executions

    def history(self):
        return repository.history()

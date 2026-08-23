from datetime import datetime


class PublicationExecutionManager:
    def execute(self, queue_item, strategy):
        sku = queue_item.get("sku")
        metadata = queue_item.get("metadata_json", queue_item) or {}
        strategy = strategy or metadata.get("strategy", {})

        result = {
            "sku": sku,
            "publication_queue_id": queue_item.get("id"),
            "workflow_run_id": queue_item.get("workflow_run_id")
            or metadata.get("workflow_run_id"),
            "product_version": queue_item.get("product_version")
            or metadata.get("product_version"),
            "status": "published",
            "marketplaces": strategy.get("marketplace_order", []),
            "publication_mode": strategy.get("publication_mode", "gradual"),
            "creative_execution": metadata.get("creative_execution", {}),
            "creative_intelligence": metadata.get(
                "creative_intelligence", {}
            ),
            "executed_at": datetime.utcnow().isoformat(),
            "message": "Produto publicado com estratégia aplicada",
        }
        return result

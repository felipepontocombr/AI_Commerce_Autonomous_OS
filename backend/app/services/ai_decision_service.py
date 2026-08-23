from app.repositories.ai_decision_repository import AIDecisionRepository


repository = AIDecisionRepository()


class AIDecisionService:
    def register_product_intelligence(
        self,
        product,
        intelligence,
        workflow_run_id=None,
        product_version=None,
    ):
        return repository.create(
            {
                "sku": product.get("sku"),
                "decision_type": "PRODUCT_INTELLIGENCE",
                "source": "product_intelligence",
                "decision_data": intelligence,
                "reason": (
                    "Produto classificado automaticamente pela camada de "
                    "inteligência"
                ),
                "workflow_run_id": workflow_run_id,
                "product_version": product_version,
            }
        )

    def history(self):
        return repository.history()

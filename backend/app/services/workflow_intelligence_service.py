from datetime import datetime

from app.creative.creative_execution_engine import CreativeExecutionEngine
from app.decision_loop.strategy_engine import StrategyEngine
from app.intelligence.creative_intelligence_service import (
    CreativeIntelligenceService,
)
from app.intelligence.product_intelligence_service import (
    ProductIntelligenceService,
)
from app.publication.queue_engine import PublicationQueueEngine
from app.services.ai_decision_service import AIDecisionService
from app.services.compliance_service import check_compliance
from app.services.listing_service import generate_listing
from app.services.product_service import create_product
from app.services.security_service import check_security
from app.services.workflow_execution_service import WorkflowExecutionService


strategy_engine = StrategyEngine()
publication_queue = PublicationQueueEngine()
ai_decision_service = AIDecisionService()
product_intelligence_service = ProductIntelligenceService()
creative_intelligence_service = CreativeIntelligenceService()
creative_engine = CreativeExecutionEngine()
workflow_execution_service = WorkflowExecutionService()


class WorkflowIntelligenceService:
    def execute(self, product, idempotency_key=None):
        execution = workflow_execution_service.begin(
            product,
            idempotency_key=idempotency_key,
        )

        if execution["mode"] == "replay":
            return execution["result"]

        run = execution["run"]
        run_id = run["run_id"]
        sku = product.get("sku")
        name = product.get("name")
        category = product.get("category")
        price = product.get("price", 0)

        workflow = {
            "sku": sku,
            "run_id": run_id,
            "current_stage": "ANALYZING",
            "completed_stages": [],
            "next_action": "continue_workflow",
            "created_at": datetime.utcnow().isoformat(),
        }

        try:
            created_product = create_product(
                sku,
                name,
                category,
                product.get("brand", "Generic"),
                product.get("cost", float(price or 0) * 0.5),
                price,
                product.get("stock", 100),
            )

            product_version = created_product.get("version")
            workflow_execution_service.progress(
                run_id,
                "PRODUCT_PERSISTED",
                product_version=product_version,
            )
            workflow["completed_stages"].append("PRODUCT_PERSISTED")

            intelligence = product_intelligence_service.analyze(
                created_product
            )
            workflow["completed_stages"].append("PRODUCT_INTELLIGENCE")
            workflow_execution_service.progress(
                run_id,
                "PRODUCT_INTELLIGENCE",
                product_version=product_version,
            )

            creative_intelligence = creative_intelligence_service.analyze(
                created_product,
                intelligence,
            )
            workflow["completed_stages"].append("CREATIVE_INTELLIGENCE")
            workflow_execution_service.progress(
                run_id,
                "CREATIVE_INTELLIGENCE",
                product_version=product_version,
            )

            ai_decision_service.register_product_intelligence(
                created_product,
                intelligence,
                workflow_run_id=run_id,
                product_version=product_version,
            )
            workflow["completed_stages"].append("AI_DECISION_RECORDED")

            strategy = strategy_engine.create_strategy(
                created_product,
                intelligence,
                creative_intelligence,
            )
            workflow["completed_stages"].append(
                "CREATIVE_MEMORY_FEEDBACK"
            )
            workflow["completed_stages"].append("OPTIMIZING")
            workflow_execution_service.progress(
                run_id,
                "OPTIMIZING",
                product_version=product_version,
            )

            creative_execution = creative_engine.generate(
                created_product,
                intelligence,
                creative_intelligence,
                strategy,
            )
            workflow["completed_stages"].append("CREATIVE_EXECUTION")

            listing = generate_listing(sku, name, category, price)
            workflow["completed_stages"].append("LISTING_CREATED")

            compliance = check_compliance(
                listing["sku"],
                listing["title"],
                listing["description"],
                listing["keywords"],
            )
            workflow["completed_stages"].append("COMPLIANCE_CHECK")

            security = check_security(
                sku,
                listing["title"],
                listing["description"],
                listing["keywords"],
                strategy["marketplace_order"],
            )
            workflow["completed_stages"].append("SECURITY_CHECK")

            queue_item = publication_queue.add_to_queue(
                {
                    **listing,
                    "strategy": strategy,
                    "creative_intelligence": creative_intelligence,
                    "creative_execution": creative_execution,
                    "workflow_run_id": run_id,
                    "product_version": product_version,
                }
            )
            workflow["completed_stages"].append("QUEUED")
            workflow["completed_stages"].append("WAITING_SCHEDULE")
            workflow["current_stage"] = "WAITING_SCHEDULE"
            workflow["next_action"] = "scheduler_execution"
            workflow["updated_at"] = datetime.utcnow().isoformat()

            result = {
                "sku": sku,
                "workflow": workflow,
                "workflow_run": {
                    "run_id": run_id,
                    "idempotency_key": run.get("idempotency_key"),
                    "idempotent_replay": False,
                    "execution_status": "COMPLETED",
                    "product_version": product_version,
                    "product_persistence_action": created_product.get(
                        "persistence_action"
                    ),
                },
                "product": created_product,
                "intelligence": intelligence,
                "creative_intelligence": creative_intelligence,
                "creative_execution": creative_execution,
                "strategy": strategy,
                "listing": listing,
                "compliance": compliance,
                "security": security,
                "publication_queue": queue_item,
                "publication_status": "WAITING_SCHEDULE",
                "next_action": "scheduler_execution",
                "status": "workflow_waiting",
            }

            workflow_execution_service.complete(
                run_id,
                result_payload=result,
                current_stage="WAITING_SCHEDULE",
            )
            return result

        except ValueError as error:
            workflow["current_stage"] = "PRODUCT_VALIDATION_FAILED"
            workflow["updated_at"] = datetime.utcnow().isoformat()
            result = {
                "sku": sku,
                "workflow": workflow,
                "workflow_run": {
                    "run_id": run_id,
                    "idempotency_key": run.get("idempotency_key"),
                    "idempotent_replay": False,
                    "execution_status": "FAILED",
                },
                "status": "workflow_failed",
                "error": str(error),
            }
            workflow_execution_service.fail(
                run_id,
                result_payload=result,
                current_stage=workflow["current_stage"],
                error_message=error,
            )
            return result
        except Exception as error:
            workflow["current_stage"] = "WORKFLOW_EXECUTION_FAILED"
            workflow["updated_at"] = datetime.utcnow().isoformat()
            failure_result = {
                "sku": sku,
                "workflow": workflow,
                "workflow_run": {
                    "run_id": run_id,
                    "idempotency_key": run.get("idempotency_key"),
                    "idempotent_replay": False,
                    "execution_status": "FAILED",
                },
                "status": "workflow_failed",
                "error": str(error),
            }
            workflow_execution_service.fail(
                run_id,
                result_payload=failure_result,
                current_stage=workflow["current_stage"],
                error_message=error,
            )
            raise

from datetime import datetime

from app.database.connection import SessionLocal
from app.models.publication_execution import PublicationExecutionModel


class ExecutionRepository:
    def create(self, execution):
        db = SessionLocal()
        try:
            execution_time = execution.get("execution_time")
            if isinstance(execution_time, str):
                execution_time = datetime.fromisoformat(execution_time)
            if execution_time is None:
                execution_time = datetime.utcnow()

            record = PublicationExecutionModel(
                sku=execution.get("sku"),
                marketplace=execution.get("marketplace"),
                status=execution.get("status"),
                execution_time=execution_time,
                workflow_run_id=execution.get("workflow_run_id"),
                publication_queue_id=execution.get("publication_queue_id"),
                product_version=execution.get("product_version"),
                result_json=execution,
            )
            db.add(record)
            db.commit()
            db.refresh(record)
            return self.to_dict(record)
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def history(self):
        db = SessionLocal()
        try:
            records = (
                db.query(PublicationExecutionModel)
                .order_by(
                    PublicationExecutionModel.execution_time.desc(),
                    PublicationExecutionModel.id.desc(),
                )
                .all()
            )
            return [self.to_dict(record) for record in records]
        finally:
            db.close()

    @staticmethod
    def to_dict(record):
        result_json = record.result_json or {}
        return {
            "id": record.id,
            "sku": record.sku,
            "marketplace": record.marketplace,
            "status": record.status,
            "execution_time": (
                record.execution_time.isoformat()
                if record.execution_time
                else None
            ),
            "workflow_run_id": record.workflow_run_id,
            "publication_queue_id": record.publication_queue_id,
            "product_version": record.product_version,
            "creative_execution": result_json.get("creative_execution", {}),
            "creative_intelligence": result_json.get(
                "creative_intelligence", {}
            ),
            "result_json": result_json,
        }

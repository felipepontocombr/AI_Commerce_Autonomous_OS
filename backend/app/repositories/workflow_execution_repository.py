from datetime import datetime

from app.database.connection import SessionLocal
from app.models.workflow_execution import WorkflowExecutionModel


class WorkflowExecutionRepository:
    def __init__(self, session_factory=SessionLocal):
        self.session_factory = session_factory

    def create(self, data):
        db = self.session_factory()
        try:
            record = WorkflowExecutionModel(
                run_id=data["run_id"],
                idempotency_key=data.get("idempotency_key"),
                request_hash=data["request_hash"],
                sku=data["sku"],
                product_version=data.get("product_version"),
                status=data.get("status", "RUNNING"),
                current_stage=data.get("current_stage", "ANALYZING"),
                request_payload=data.get("request_payload", {}),
                result_payload=data.get("result_payload"),
                error_message=data.get("error_message"),
                created_at=data.get("created_at", datetime.utcnow()),
                updated_at=data.get("updated_at", datetime.utcnow()),
                completed_at=data.get("completed_at"),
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

    def get_by_run_id(self, run_id):
        db = self.session_factory()
        try:
            record = (
                db.query(WorkflowExecutionModel)
                .filter(WorkflowExecutionModel.run_id == run_id)
                .one_or_none()
            )
            return self.to_dict(record) if record else None
        finally:
            db.close()

    def get_by_idempotency_key(self, idempotency_key):
        if not idempotency_key:
            return None

        db = self.session_factory()
        try:
            record = (
                db.query(WorkflowExecutionModel)
                .filter(
                    WorkflowExecutionModel.idempotency_key
                    == idempotency_key
                )
                .one_or_none()
            )
            return self.to_dict(record) if record else None
        finally:
            db.close()

    def update_progress(
        self,
        run_id,
        current_stage,
        status="RUNNING",
        product_version=None,
    ):
        return self._update(
            run_id,
            current_stage=current_stage,
            status=status,
            product_version=product_version,
            updated_at=datetime.utcnow(),
        )

    def complete(self, run_id, result_payload, current_stage):
        now = datetime.utcnow()
        return self._update(
            run_id,
            status="COMPLETED",
            current_stage=current_stage,
            result_payload=result_payload,
            error_message=None,
            updated_at=now,
            completed_at=now,
        )

    def fail(self, run_id, result_payload, current_stage, error_message):
        now = datetime.utcnow()
        return self._update(
            run_id,
            status="FAILED",
            current_stage=current_stage,
            result_payload=result_payload,
            error_message=error_message,
            updated_at=now,
            completed_at=now,
        )

    def history(self, sku=None, status=None, limit=500):
        db = self.session_factory()
        try:
            query = db.query(WorkflowExecutionModel)
            if sku:
                query = query.filter(WorkflowExecutionModel.sku == sku)
            if status:
                query = query.filter(WorkflowExecutionModel.status == status)

            records = (
                query.order_by(
                    WorkflowExecutionModel.created_at.desc(),
                    WorkflowExecutionModel.id.desc(),
                )
                .limit(limit)
                .all()
            )
            return [self.to_dict(record) for record in records]
        finally:
            db.close()

    def _update(self, run_id, **values):
        db = self.session_factory()
        try:
            record = (
                db.query(WorkflowExecutionModel)
                .filter(WorkflowExecutionModel.run_id == run_id)
                .one_or_none()
            )
            if record is None:
                return None

            for field, value in values.items():
                if value is not None or field in {
                    "result_payload",
                    "error_message",
                    "completed_at",
                }:
                    setattr(record, field, value)

            db.commit()
            db.refresh(record)
            return self.to_dict(record)
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    @staticmethod
    def to_dict(record):
        return {
            "id": record.id,
            "run_id": record.run_id,
            "idempotency_key": record.idempotency_key,
            "request_hash": record.request_hash,
            "sku": record.sku,
            "product_version": record.product_version,
            "status": record.status,
            "current_stage": record.current_stage,
            "request_payload": record.request_payload or {},
            "result_payload": record.result_payload,
            "error_message": record.error_message,
            "created_at": record.created_at.isoformat(),
            "updated_at": record.updated_at.isoformat(),
            "completed_at": (
                record.completed_at.isoformat()
                if record.completed_at
                else None
            ),
        }

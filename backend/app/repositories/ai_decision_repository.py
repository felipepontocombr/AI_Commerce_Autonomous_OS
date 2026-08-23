from datetime import datetime

from app.database.connection import SessionLocal
from app.models.ai_decision_history import AIDecisionHistoryModel


class AIDecisionRepository:
    def create(self, decision):
        db = SessionLocal()
        try:
            record = AIDecisionHistoryModel(
                sku=decision.get("sku"),
                decision_type=decision.get("decision_type"),
                source=decision.get("source"),
                decision_data=decision.get("decision_data"),
                reason=decision.get("reason"),
                workflow_run_id=decision.get("workflow_run_id"),
                product_version=decision.get("product_version"),
                created_at=datetime.utcnow(),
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
                db.query(AIDecisionHistoryModel)
                .order_by(
                    AIDecisionHistoryModel.created_at.desc(),
                    AIDecisionHistoryModel.id.desc(),
                )
                .all()
            )
            return [self.to_dict(record) for record in records]
        finally:
            db.close()

    @staticmethod
    def to_dict(record):
        return {
            "id": record.id,
            "sku": record.sku,
            "decision_type": record.decision_type,
            "source": record.source,
            "decision_data": record.decision_data,
            "reason": record.reason,
            "workflow_run_id": record.workflow_run_id,
            "product_version": record.product_version,
            "created_at": record.created_at.isoformat(),
        }

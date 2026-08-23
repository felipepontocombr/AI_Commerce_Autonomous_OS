from datetime import datetime

from sqlalchemy import func

from app.database.connection import SessionLocal
from app.models.publication_queue import PublicationQueueModel


class PublicationRepository:
    def create(self, item):
        db = SessionLocal()
        try:
            scheduled_at = item.get("scheduled_at")
            if isinstance(scheduled_at, str):
                scheduled_at = datetime.fromisoformat(scheduled_at)

            record = PublicationQueueModel(
                sku=item.get("sku"),
                title=item.get("title"),
                status=item.get("status", "WAITING_SCHEDULE"),
                priority=item.get("priority", 5),
                queue_position=item.get("queue_position"),
                delay_minutes=item.get("delay_minutes"),
                scheduled_at=scheduled_at,
                workflow_run_id=item.get("workflow_run_id"),
                product_version=item.get("product_version"),
                metadata_json=item,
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

    def pending(self):
        db = SessionLocal()
        try:
            records = (
                db.query(PublicationQueueModel)
                .filter(
                    PublicationQueueModel.status.in_(
                        ["WAITING_SCHEDULE", "READY_FOR_EXECUTION"]
                    )
                )
                .order_by(
                    PublicationQueueModel.scheduled_at.asc(),
                    PublicationQueueModel.id.asc(),
                )
                .all()
            )
            return [self.to_dict(record) for record in records]
        finally:
            db.close()

    def find_by_workflow_run_id(self, workflow_run_id):
        if not workflow_run_id:
            return None
        db = SessionLocal()
        try:
            record = (
                db.query(PublicationQueueModel)
                .filter(
                    PublicationQueueModel.workflow_run_id == workflow_run_id
                )
                .one_or_none()
            )
            return self.to_dict(record) if record else None
        finally:
            db.close()

    def next_position(self):
        db = SessionLocal()
        try:
            current = db.query(
                func.max(PublicationQueueModel.queue_position)
            ).scalar()
            return int(current or 0) + 1
        finally:
            db.close()

    def update_status(self, sku, status, queue_id=None):
        db = SessionLocal()
        try:
            query = db.query(PublicationQueueModel)
            if queue_id is not None:
                query = query.filter(PublicationQueueModel.id == queue_id)
            else:
                query = (
                    query.filter(PublicationQueueModel.sku == sku)
                    .order_by(PublicationQueueModel.id.desc())
                )

            record = query.first()
            if record:
                record.status = status
                db.commit()
                db.refresh(record)
                return self.to_dict(record)
            return None
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def history(self):
        db = SessionLocal()
        try:
            records = (
                db.query(PublicationQueueModel)
                .order_by(PublicationQueueModel.id.asc())
                .all()
            )
            return [self.to_dict(record) for record in records]
        finally:
            db.close()

    @staticmethod
    def to_dict(record):
        return {
            "id": record.id,
            "organization_id": getattr(record, "organization_id", None),
            "sku": record.sku,
            "title": record.title,
            "status": record.status,
            "priority": record.priority,
            "queue_position": record.queue_position,
            "delay_minutes": record.delay_minutes,
            "scheduled_at": (
                record.scheduled_at.isoformat()
                if record.scheduled_at
                else None
            ),
            "workflow_run_id": record.workflow_run_id,
            "product_version": record.product_version,
            "metadata_json": record.metadata_json or {},
        }

from datetime import datetime

from app.database.connection import SessionLocal
from app.models.creative_performance import CreativePerformanceModel


class CreativeMemoryRepository:
    def __init__(self, session_factory=SessionLocal):
        self.session_factory = session_factory

    def create(self, performance):
        db = self.session_factory()
        try:
            record = CreativePerformanceModel(
                sku=performance.get("sku"),
                marketplace=performance.get("marketplace"),
                creative_type=performance.get("creative_type"),
                hook=performance.get("hook"),
                views=performance.get("views", 0),
                clicks=performance.get("clicks", 0),
                sales=performance.get("sales", 0),
                conversion_rate=performance.get("conversion_rate", 0.0),
                created_at=performance.get("created_at", datetime.utcnow()),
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

    def history(
        self,
        sku=None,
        marketplace=None,
        creative_type=None,
        limit=500,
    ):
        db = self.session_factory()
        try:
            query = db.query(CreativePerformanceModel)
            if sku:
                query = query.filter(CreativePerformanceModel.sku == sku)
            if marketplace:
                query = query.filter(
                    CreativePerformanceModel.marketplace == marketplace
                )
            if creative_type:
                query = query.filter(
                    CreativePerformanceModel.creative_type == creative_type
                )
            records = (
                query.order_by(
                    CreativePerformanceModel.created_at.desc(),
                    CreativePerformanceModel.id.desc(),
                )
                .limit(limit)
                .all()
            )
            return [self.to_dict(record) for record in records]
        finally:
            db.close()

    def count(self, sku=None):
        db = self.session_factory()
        try:
            query = db.query(CreativePerformanceModel)
            if sku:
                query = query.filter(CreativePerformanceModel.sku == sku)
            return query.count()
        finally:
            db.close()

    @staticmethod
    def to_dict(record):
        return {
            "id": record.id,
            "sku": record.sku,
            "marketplace": record.marketplace,
            "creative_type": record.creative_type,
            "hook": record.hook,
            "views": record.views,
            "clicks": record.clicks,
            "sales": record.sales,
            "conversion_rate": round(
                float(record.conversion_rate or 0.0),
                4,
            ),
            "workflow_run_id": record.workflow_run_id,
            "publication_queue_id": record.publication_queue_id,
            "publication_execution_id": record.publication_execution_id,
            "product_version": record.product_version,
            "ingestion_id": record.ingestion_id,
            "external_event_id": record.external_event_id,
            "source": record.source,
            "metric_mode": record.metric_mode,
            "event_occurred_at": (
                record.event_occurred_at.isoformat()
                if record.event_occurred_at
                else None
            ),
            "created_at": (
                record.created_at.isoformat()
                if record.created_at
                else None
            ),
        }

from datetime import datetime
from datetime import timezone

from sqlalchemy import func
from sqlalchemy.exc import IntegrityError

from app.database.connection import SessionLocal
from app.models.creative_performance import CreativePerformanceModel
from app.models.performance_ingestion import PerformanceEventRegistryModel
from app.models.performance_ingestion import PerformanceIngestionModel


def utc_now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class PerformanceIngestionRepository:
    def __init__(self, session_factory=SessionLocal):
        self.session_factory = session_factory

    def get_registry(self, event_key):
        db = self.session_factory()
        try:
            record = (
                db.query(PerformanceEventRegistryModel)
                .filter(PerformanceEventRegistryModel.event_key == event_key)
                .one_or_none()
            )
            return self.registry_to_dict(record) if record else None
        finally:
            db.close()

    def accept(self, history_data, performance_data=None):
        db = self.session_factory()
        now = utc_now()
        try:
            registry = PerformanceEventRegistryModel(
                event_key=history_data["event_key"],
                accepted_payload_hash=history_data["payload_hash"],
                source=history_data["source"],
                source_account=history_data.get("source_account"),
                marketplace=history_data["marketplace"],
                external_event_id=history_data["external_event_id"],
                accepted_ingestion_id=history_data["ingestion_id"],
                attempt_count=1,
                created_at=now,
                last_seen_at=now,
            )
            db.add(registry)
            db.flush()

            performance = None
            if performance_data is not None:
                performance = CreativePerformanceModel(**performance_data)
                db.add(performance)
                db.flush()
                registry.creative_performance_id = performance.id

            history = PerformanceIngestionModel(
                **history_data,
                status="ACCEPTED",
                sync_status="SYNCED" if performance else "NO_CHANGE",
                retry_count=0,
                creative_performance_id=(performance.id if performance else None),
                processed_at=now,
            )
            db.add(history)
            db.commit()
            db.refresh(history)
            if performance:
                db.refresh(performance)
            db.refresh(registry)
            return {
                "mode": "accepted",
                "ingestion": self.history_to_dict(history),
                "performance": self.performance_to_dict(performance),
                "registry": self.registry_to_dict(registry),
            }
        except IntegrityError:
            db.rollback()
            return self.create_duplicate(history_data)
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def create_duplicate(self, history_data):
        db = self.session_factory()
        now = utc_now()
        try:
            registry = (
                db.query(PerformanceEventRegistryModel)
                .filter(
                    PerformanceEventRegistryModel.event_key
                    == history_data["event_key"]
                )
                .with_for_update()
                .one_or_none()
            )
            if registry is None:
                raise RuntimeError(
                    "Evento duplicado detectado, mas o registro original não foi encontrado"
                )

            registry.attempt_count = int(registry.attempt_count or 1) + 1
            registry.last_seen_at = now
            retry_count = registry.attempt_count - 1
            mismatch = (
                registry.accepted_payload_hash != history_data["payload_hash"]
            )

            original = (
                db.query(PerformanceIngestionModel)
                .filter(
                    PerformanceIngestionModel.ingestion_id
                    == registry.accepted_ingestion_id
                )
                .one_or_none()
            )
            duplicate_data = dict(history_data)
            if original is not None:
                inherited_fields = (
                    "workflow_run_id",
                    "publication_queue_id",
                    "publication_execution_id",
                    "product_version",
                    "creative_type",
                    "hook",
                    "attribution_key",
                    "attribution_method",
                    "attribution_confidence",
                    "attribution_warnings",
                    "views",
                    "clicks",
                    "sales",
                    "delta_views",
                    "delta_clicks",
                    "delta_sales",
                    "conversion_rate",
                    "snapshot_version",
                    "collection_window_start",
                    "collection_window_end",
                    "event_occurred_at",
                )
                for field in inherited_fields:
                    if duplicate_data.get(field) is None:
                        duplicate_data[field] = getattr(original, field)

            history = PerformanceIngestionModel(
                **duplicate_data,
                status="DUPLICATE",
                sync_status="DUPLICATE_IGNORED",
                retry_count=retry_count,
                duplicate_of_ingestion_id=registry.accepted_ingestion_id,
                creative_performance_id=registry.creative_performance_id,
                error_code=("DUPLICATE_PAYLOAD_MISMATCH" if mismatch else None),
                error_message=(
                    "External event ID já foi aceito com payload diferente"
                    if mismatch
                    else None
                ),
                processed_at=now,
            )
            db.add(history)
            db.commit()
            db.refresh(history)
            db.refresh(registry)
            return {
                "mode": "duplicate",
                "ingestion": self.history_to_dict(history),
                "performance": self.get_performance(
                    registry.creative_performance_id
                ),
                "registry": self.registry_to_dict(registry),
            }
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def create_rejected(self, history_data, error_code, error_message):
        db = self.session_factory()
        now = utc_now()
        try:
            history = PerformanceIngestionModel(
                **history_data,
                status="REJECTED",
                sync_status="REJECTED",
                retry_count=0,
                error_code=error_code,
                error_message=error_message,
                processed_at=now,
            )
            db.add(history)
            db.commit()
            db.refresh(history)
            return {
                "mode": "rejected",
                "ingestion": self.history_to_dict(history),
                "performance": None,
                "registry": None,
            }
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def latest_cumulative_snapshot(
        self,
        source,
        source_account,
        marketplace,
        attribution_key,
    ):
        db = self.session_factory()
        try:
            query = db.query(PerformanceIngestionModel).filter(
                PerformanceIngestionModel.status == "ACCEPTED",
                PerformanceIngestionModel.metric_mode == "cumulative",
                PerformanceIngestionModel.source == source,
                PerformanceIngestionModel.marketplace == marketplace,
                PerformanceIngestionModel.attribution_key == attribution_key,
            )
            if source_account is None:
                query = query.filter(
                    PerformanceIngestionModel.source_account.is_(None)
                )
            else:
                query = query.filter(
                    PerformanceIngestionModel.source_account == source_account
                )
            record = query.order_by(PerformanceIngestionModel.id.desc()).first()
            return self.history_to_dict(record) if record else None
        finally:
            db.close()

    def get(self, ingestion_id):
        db = self.session_factory()
        try:
            record = (
                db.query(PerformanceIngestionModel)
                .filter(PerformanceIngestionModel.ingestion_id == ingestion_id)
                .one_or_none()
            )
            return self.history_to_dict(record) if record else None
        finally:
            db.close()

    def get_performance(self, performance_id):
        if not performance_id:
            return None
        db = self.session_factory()
        try:
            record = (
                db.query(CreativePerformanceModel)
                .filter(CreativePerformanceModel.id == performance_id)
                .one_or_none()
            )
            return self.performance_to_dict(record) if record else None
        finally:
            db.close()

    def history(
        self,
        status=None,
        sku=None,
        marketplace=None,
        source=None,
        workflow_run_id=None,
        limit=500,
    ):
        db = self.session_factory()
        try:
            query = db.query(PerformanceIngestionModel)
            if status:
                query = query.filter(PerformanceIngestionModel.status == status)
            if sku:
                query = query.filter(PerformanceIngestionModel.sku == sku)
            if marketplace:
                query = query.filter(
                    PerformanceIngestionModel.marketplace == marketplace
                )
            if source:
                query = query.filter(PerformanceIngestionModel.source == source)
            if workflow_run_id:
                query = query.filter(
                    PerformanceIngestionModel.workflow_run_id
                    == workflow_run_id
                )

            records = (
                query.order_by(
                    PerformanceIngestionModel.received_at.desc(),
                    PerformanceIngestionModel.id.desc(),
                )
                .limit(limit)
                .all()
            )
            return [self.history_to_dict(record) for record in records]
        finally:
            db.close()

    def summary(self):
        db = self.session_factory()
        try:
            rows = (
                db.query(
                    PerformanceIngestionModel.status,
                    func.count(PerformanceIngestionModel.id),
                )
                .group_by(PerformanceIngestionModel.status)
                .all()
            )
            counts = {status: int(total) for status, total in rows}
            return {
                "accepted": counts.get("ACCEPTED", 0),
                "duplicate": counts.get("DUPLICATE", 0),
                "rejected": counts.get("REJECTED", 0),
                "total": sum(counts.values()),
            }
        finally:
            db.close()

    @staticmethod
    def history_to_dict(record):
        if record is None:
            return None
        datetime_fields = (
            "collection_window_start",
            "collection_window_end",
            "event_occurred_at",
            "received_at",
            "processed_at",
        )
        result = {
            "id": record.id,
            "ingestion_id": record.ingestion_id,
            "event_key": record.event_key,
            "payload_hash": record.payload_hash,
            "external_event_id": record.external_event_id,
            "source": record.source,
            "source_account": record.source_account,
            "marketplace": record.marketplace,
            "metric_mode": record.metric_mode,
            "status": record.status,
            "sync_status": record.sync_status,
            "retry_count": record.retry_count,
            "sku": record.sku,
            "workflow_run_id": record.workflow_run_id,
            "publication_queue_id": record.publication_queue_id,
            "publication_execution_id": record.publication_execution_id,
            "product_version": record.product_version,
            "creative_performance_id": record.creative_performance_id,
            "creative_type": record.creative_type,
            "hook": record.hook,
            "attribution_key": record.attribution_key,
            "attribution_method": record.attribution_method,
            "attribution_confidence": record.attribution_confidence,
            "attribution_warnings": record.attribution_warnings or [],
            "views": record.views,
            "clicks": record.clicks,
            "sales": record.sales,
            "delta_views": record.delta_views,
            "delta_clicks": record.delta_clicks,
            "delta_sales": record.delta_sales,
            "conversion_rate": (
                round(float(record.conversion_rate), 4)
                if record.conversion_rate is not None
                else None
            ),
            "snapshot_version": record.snapshot_version,
            "duplicate_of_ingestion_id": record.duplicate_of_ingestion_id,
            "error_code": record.error_code,
            "error_message": record.error_message,
            "raw_payload": record.raw_payload or {},
            "metadata": record.metadata_json or {},
        }
        for field in datetime_fields:
            value = getattr(record, field)
            result[field] = value.isoformat() if value else None
        return result

    @staticmethod
    def registry_to_dict(record):
        if record is None:
            return None
        return {
            "id": record.id,
            "event_key": record.event_key,
            "accepted_payload_hash": record.accepted_payload_hash,
            "source": record.source,
            "source_account": record.source_account,
            "marketplace": record.marketplace,
            "external_event_id": record.external_event_id,
            "accepted_ingestion_id": record.accepted_ingestion_id,
            "creative_performance_id": record.creative_performance_id,
            "attempt_count": record.attempt_count,
            "created_at": record.created_at.isoformat(),
            "last_seen_at": record.last_seen_at.isoformat(),
        }

    @staticmethod
    def performance_to_dict(record):
        if record is None:
            return None
        return {
            "id": record.id,
            "sku": record.sku,
            "marketplace": record.marketplace,
            "creative_type": record.creative_type,
            "hook": record.hook,
            "views": record.views,
            "clicks": record.clicks,
            "sales": record.sales,
            "conversion_rate": round(float(record.conversion_rate or 0.0), 4),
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
            "created_at": record.created_at.isoformat(),
        }

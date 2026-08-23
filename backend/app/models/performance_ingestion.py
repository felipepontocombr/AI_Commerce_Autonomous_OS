from sqlalchemy import BigInteger
from sqlalchemy import CheckConstraint
from sqlalchemy import Column
from sqlalchemy import DateTime
from sqlalchemy import Float
from sqlalchemy import Index
from sqlalchemy import Integer
from sqlalchemy import JSON
from sqlalchemy import String
from sqlalchemy import Text
from sqlalchemy import func
from sqlalchemy import text

from app.database.connection import Base


class PerformanceIngestionModel(Base):
    __tablename__ = "performance_ingestion_history"
    __table_args__ = (
        Index(
            "uq_performance_ingestion_ingestion_id",
            "ingestion_id",
            unique=True,
        ),
        CheckConstraint(
            "status IN ('ACCEPTED', 'DUPLICATE', 'REJECTED')",
            name="ck_performance_ingestion_status",
        ),
        CheckConstraint(
            "metric_mode IS NULL OR metric_mode IN ('incremental', 'cumulative')",
            name="ck_performance_ingestion_metric_mode",
        ),
        CheckConstraint(
            "attribution_confidence IS NULL OR "
            "(attribution_confidence >= 0 AND attribution_confidence <= 1)",
            name="ck_performance_ingestion_attribution_confidence",
        ),
        CheckConstraint(
            "retry_count >= 0",
            name="ck_performance_ingestion_retry_count_nonnegative",
        ),
        Index(
            "ix_performance_ingestion_event_status",
            "event_key",
            "status",
        ),
        Index(
            "ix_performance_ingestion_attribution_created",
            "attribution_key",
            "received_at",
        ),
        Index(
            "ix_performance_ingestion_sku_marketplace_created",
            "sku",
            "marketplace",
            "received_at",
        ),
    )

    id = Column(Integer, primary_key=True)
    ingestion_id = Column(String, nullable=False)
    event_key = Column(String, nullable=False, index=True)
    payload_hash = Column(String, nullable=False, index=True)
    external_event_id = Column(String, index=True)
    source = Column(String, index=True)
    source_account = Column(String)
    marketplace = Column(String, index=True)
    metric_mode = Column(String)
    status = Column(String, nullable=False, index=True)
    sync_status = Column(String, nullable=False, index=True)
    retry_count = Column(
        Integer,
        nullable=False,
        default=0,
        server_default=text("0"),
    )

    sku = Column(String, index=True)
    workflow_run_id = Column(String, index=True)
    publication_queue_id = Column(Integer, index=True)
    publication_execution_id = Column(Integer, index=True)
    product_version = Column(Integer)
    creative_performance_id = Column(Integer, index=True)
    creative_type = Column(String)
    hook = Column(Text)

    attribution_key = Column(String, index=True)
    attribution_method = Column(String)
    attribution_confidence = Column(Float)
    attribution_warnings = Column(JSON)

    views = Column(BigInteger)
    clicks = Column(BigInteger)
    sales = Column(BigInteger)
    delta_views = Column(BigInteger)
    delta_clicks = Column(BigInteger)
    delta_sales = Column(BigInteger)
    conversion_rate = Column(Float)

    snapshot_version = Column(Integer)
    collection_window_start = Column(DateTime)
    collection_window_end = Column(DateTime)
    event_occurred_at = Column(DateTime)
    received_at = Column(
        DateTime,
        nullable=False,
        index=True,
        server_default=func.now(),
    )
    processed_at = Column(DateTime)

    duplicate_of_ingestion_id = Column(String, index=True)
    error_code = Column(String, index=True)
    error_message = Column(Text)
    raw_payload = Column(JSON)
    metadata_json = Column(JSON)


class PerformanceEventRegistryModel(Base):
    __tablename__ = "performance_event_registry"
    __table_args__ = (
        Index(
            "uq_performance_event_registry_event_key",
            "event_key",
            unique=True,
        ),
        Index(
            "uq_performance_event_registry_ingestion_id",
            "accepted_ingestion_id",
            unique=True,
        ),
        CheckConstraint(
            "attempt_count >= 1",
            name="ck_performance_event_registry_attempt_count_positive",
        ),
    )

    id = Column(Integer, primary_key=True)
    event_key = Column(String, nullable=False)
    accepted_payload_hash = Column(String, nullable=False)
    source = Column(String, nullable=False)
    source_account = Column(String)
    marketplace = Column(String, nullable=False)
    external_event_id = Column(String, nullable=False)
    accepted_ingestion_id = Column(String, nullable=False)
    creative_performance_id = Column(Integer)
    attempt_count = Column(
        Integer,
        nullable=False,
        default=1,
        server_default=text("1"),
    )
    created_at = Column(
        DateTime,
        nullable=False,
        server_default=func.now(),
    )
    last_seen_at = Column(
        DateTime,
        nullable=False,
        server_default=func.now(),
    )

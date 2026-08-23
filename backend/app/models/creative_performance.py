from datetime import datetime

from sqlalchemy import BigInteger
from sqlalchemy import CheckConstraint
from sqlalchemy import Column
from sqlalchemy import DateTime
from sqlalchemy import Float
from sqlalchemy import Index
from sqlalchemy import Integer
from sqlalchemy import String
from sqlalchemy import Text
from sqlalchemy import text

from app.database.connection import Base


class CreativePerformanceModel(Base):
    __tablename__ = "creative_performance_history"
    __table_args__ = (
        CheckConstraint(
            "views >= 0",
            name="ck_creative_performance_views_nonnegative",
        ),
        CheckConstraint(
            "clicks >= 0",
            name="ck_creative_performance_clicks_nonnegative",
        ),
        CheckConstraint(
            "sales >= 0",
            name="ck_creative_performance_sales_nonnegative",
        ),
        CheckConstraint(
            "clicks <= views",
            name="ck_creative_performance_clicks_le_views",
        ),
        CheckConstraint(
            "sales <= clicks",
            name="ck_creative_performance_sales_le_clicks",
        ),
        CheckConstraint(
            "conversion_rate >= 0 AND conversion_rate <= 100",
            name="ck_creative_performance_conversion_range",
        ),
        Index(
            "ix_creative_performance_sku_marketplace_created_at",
            "sku",
            "marketplace",
            "created_at",
        ),
        Index(
            "uq_creative_performance_ingestion_id",
            "ingestion_id",
            unique=True,
        ),
    )

    id = Column(Integer, primary_key=True)
    sku = Column(String, nullable=False, index=True)
    marketplace = Column(String, nullable=False, index=True)
    creative_type = Column(String, nullable=False, index=True)
    hook = Column(Text, nullable=False)
    views = Column(
        BigInteger,
        nullable=False,
        default=0,
        server_default=text("0"),
    )
    clicks = Column(
        BigInteger,
        nullable=False,
        default=0,
        server_default=text("0"),
    )
    sales = Column(
        BigInteger,
        nullable=False,
        default=0,
        server_default=text("0"),
    )
    conversion_rate = Column(
        Float,
        nullable=False,
        default=0.0,
        server_default=text("0"),
    )

    workflow_run_id = Column(String, index=True)
    publication_queue_id = Column(Integer, index=True)
    publication_execution_id = Column(Integer, index=True)
    product_version = Column(Integer)
    ingestion_id = Column(String)
    external_event_id = Column(String, index=True)
    source = Column(String, index=True)
    metric_mode = Column(String)
    event_occurred_at = Column(DateTime)

    created_at = Column(
        DateTime,
        nullable=False,
        default=datetime.utcnow,
        server_default=text("CURRENT_TIMESTAMP"),
        index=True,
    )

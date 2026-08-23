from sqlalchemy import CheckConstraint
from sqlalchemy import Column
from sqlalchemy import DateTime
from sqlalchemy import Index
from sqlalchemy import Integer
from sqlalchemy import JSON
from sqlalchemy import String
from sqlalchemy import func

from app.database.connection import Base


class MarketplaceOAuthSessionModel(Base):
    __tablename__ = "marketplace_oauth_sessions"
    __table_args__ = (
        Index(
            "uq_marketplace_oauth_sessions_session_id",
            "oauth_session_id",
            unique=True,
        ),
        Index(
            "uq_marketplace_oauth_sessions_state_hash",
            "state_hash",
            unique=True,
        ),
        Index(
            "ix_marketplace_oauth_sessions_due",
            "status",
            "expires_at",
        ),
        CheckConstraint(
            "status IN ('PENDING', 'USED', 'EXPIRED', 'FAILED', 'CANCELLED')",
            name="ck_marketplace_oauth_sessions_status",
        ),
    )

    id = Column(Integer, primary_key=True)
    oauth_session_id = Column(String(128), nullable=False)
    marketplace = Column(String(64), nullable=False, index=True)
    state_hash = Column(String(128), nullable=False)
    pkce_secret_reference = Column(String(255))
    redirect_uri_hash = Column(String(128), nullable=False)
    status = Column(
        String(32),
        nullable=False,
        default="PENDING",
        server_default="PENDING",
        index=True,
    )
    expires_at = Column(DateTime, nullable=False, index=True)
    used_at = Column(DateTime)
    error_code = Column(String(128), index=True)
    created_at = Column(
        DateTime,
        nullable=False,
        server_default=func.now(),
    )
    updated_at = Column(
        DateTime,
        nullable=False,
        server_default=func.now(),
    )


class MarketplaceListingMappingModel(Base):
    __tablename__ = "marketplace_listing_mappings"
    __table_args__ = (
        Index(
            "uq_marketplace_listing_mappings_mapping_id",
            "mapping_id",
            unique=True,
        ),
        Index(
            "uq_marketplace_listing_mappings_account_listing",
            "account_id",
            "external_listing_id",
            unique=True,
        ),
        Index(
            "ix_marketplace_listing_mappings_account_status",
            "account_id",
            "status",
        ),
        CheckConstraint(
            "status IN ('ACTIVE', 'DISABLED', 'ERROR')",
            name="ck_marketplace_listing_mappings_status",
        ),
        CheckConstraint(
            "product_version >= 1",
            name="ck_marketplace_listing_mappings_product_version_positive",
        ),
    )

    id = Column(Integer, primary_key=True)
    mapping_id = Column(String(128), nullable=False)
    account_id = Column(String(128), nullable=False, index=True)
    marketplace = Column(String(64), nullable=False, index=True)
    external_listing_id = Column(String(255), nullable=False, index=True)
    sku = Column(String(255), nullable=False, index=True)
    workflow_run_id = Column(String(255), nullable=False, index=True)
    publication_queue_id = Column(Integer, nullable=False, index=True)
    publication_execution_id = Column(Integer, index=True)
    product_version = Column(Integer, nullable=False)
    status = Column(
        String(32),
        nullable=False,
        default="ACTIVE",
        server_default="ACTIVE",
        index=True,
    )
    metadata_json = Column(JSON, nullable=False, default=dict)
    created_at = Column(
        DateTime,
        nullable=False,
        server_default=func.now(),
    )
    updated_at = Column(
        DateTime,
        nullable=False,
        server_default=func.now(),
    )

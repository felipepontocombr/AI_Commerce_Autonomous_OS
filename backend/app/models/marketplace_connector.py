from sqlalchemy import Boolean
from sqlalchemy import CheckConstraint
from sqlalchemy import Column
from sqlalchemy import DateTime
from sqlalchemy import Index
from sqlalchemy import Integer
from sqlalchemy import JSON
from sqlalchemy import String
from sqlalchemy import Text
from sqlalchemy import false
from sqlalchemy import func
from sqlalchemy import text
from sqlalchemy import true

from app.database.connection import Base


class MarketplaceConnectorAccountModel(Base):
    __tablename__ = "marketplace_connector_accounts"
    __table_args__ = (
        Index(
            "uq_marketplace_connector_accounts_account_id",
            "account_id",
            unique=True,
        ),
        CheckConstraint(
            "status IN ('ACTIVE', 'DISABLED', 'ERROR')",
            name="ck_marketplace_connector_accounts_status",
        ),
        CheckConstraint(
            "connector_type IN ('mock', 'api')",
            name="ck_marketplace_connector_accounts_type",
        ),
        CheckConstraint(
            "sync_interval_minutes >= 1",
            name="ck_marketplace_connector_accounts_interval",
        ),
        CheckConstraint(
            "rate_limit_requests >= 1",
            name="ck_marketplace_connector_accounts_rate_limit",
        ),
        CheckConstraint(
            "rate_limit_window_seconds >= 1",
            name="ck_marketplace_connector_accounts_rate_window",
        ),
        Index(
            "ix_marketplace_connector_accounts_due",
            "status",
            "sync_enabled",
            "next_sync_at",
        ),
    )

    id = Column(Integer, primary_key=True)
    account_id = Column(String, nullable=False)
    marketplace = Column(String, nullable=False, index=True)
    display_name = Column(String, nullable=False)
    external_account_id = Column(String, index=True)
    connector_type = Column(
        String,
        nullable=False,
        default="mock",
        server_default="mock",
    )
    credential_reference = Column(String)
    settings_json = Column(JSON, nullable=False, default=dict)
    status = Column(
        String,
        nullable=False,
        default="ACTIVE",
        server_default="ACTIVE",
        index=True,
    )
    sync_enabled = Column(
        Boolean,
        nullable=False,
        default=True,
        server_default=true(),
        index=True,
    )
    sync_interval_minutes = Column(
        Integer,
        nullable=False,
        default=60,
        server_default=text("60"),
    )
    rate_limit_requests = Column(
        Integer,
        nullable=False,
        default=60,
        server_default=text("60"),
    )
    rate_limit_window_seconds = Column(
        Integer,
        nullable=False,
        default=60,
        server_default=text("60"),
    )
    consecutive_failures = Column(
        Integer,
        nullable=False,
        default=0,
        server_default=text("0"),
    )
    last_error_code = Column(String)
    last_error_at = Column(DateTime)
    last_sync_at = Column(DateTime)
    next_sync_at = Column(DateTime, index=True)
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


class MarketplaceSyncCursorModel(Base):
    __tablename__ = "marketplace_sync_cursors"
    __table_args__ = (
        Index(
            "uq_marketplace_sync_cursors_account_id",
            "account_id",
            unique=True,
        ),
    )

    id = Column(Integer, primary_key=True)
    account_id = Column(String, nullable=False)
    cursor_value = Column(String)
    cursor_state = Column(JSON, nullable=False, default=dict)
    last_event_at = Column(DateTime)
    last_snapshot_version = Column(Integer)
    last_successful_sync_at = Column(DateTime)
    updated_at = Column(
        DateTime,
        nullable=False,
        server_default=func.now(),
    )


class MarketplaceSyncRunModel(Base):
    __tablename__ = "marketplace_sync_runs"
    __table_args__ = (
        Index(
            "uq_marketplace_sync_runs_sync_run_id",
            "sync_run_id",
            unique=True,
        ),
        CheckConstraint(
            "status IN ('RUNNING', 'SUCCESS', 'PARTIAL', 'FAILED', "
            "'DRY_RUN', 'RATE_LIMITED', 'SKIPPED')",
            name="ck_marketplace_sync_runs_status",
        ),
        CheckConstraint(
            "fetched_count >= 0 AND accepted_count >= 0 AND "
            "duplicate_count >= 0 AND rejected_count >= 0 AND "
            "request_count >= 0",
            name="ck_marketplace_sync_runs_counts_nonnegative",
        ),
        Index(
            "ix_marketplace_sync_runs_account_started",
            "account_id",
            "started_at",
        ),
    )

    id = Column(Integer, primary_key=True)
    sync_run_id = Column(String, nullable=False)
    account_id = Column(String, nullable=False, index=True)
    marketplace = Column(String, nullable=False, index=True)
    connector_type = Column(String, nullable=False)
    trigger_source = Column(String, nullable=False, index=True)
    dry_run = Column(
        Boolean,
        nullable=False,
        default=False,
        server_default=false(),
    )
    status = Column(String, nullable=False, index=True)
    cursor_before = Column(JSON)
    cursor_after = Column(JSON)
    fetched_count = Column(
        Integer,
        nullable=False,
        default=0,
        server_default=text("0"),
    )
    accepted_count = Column(
        Integer,
        nullable=False,
        default=0,
        server_default=text("0"),
    )
    duplicate_count = Column(
        Integer,
        nullable=False,
        default=0,
        server_default=text("0"),
    )
    rejected_count = Column(
        Integer,
        nullable=False,
        default=0,
        server_default=text("0"),
    )
    request_count = Column(
        Integer,
        nullable=False,
        default=0,
        server_default=text("0"),
    )
    rate_limit_remaining = Column(Integer)
    error_code = Column(String, index=True)
    error_message = Column(Text)
    details_json = Column(JSON)
    started_at = Column(
        DateTime,
        nullable=False,
        index=True,
        server_default=func.now(),
    )
    completed_at = Column(DateTime)


class MarketplaceSyncDeadLetterModel(Base):
    __tablename__ = "marketplace_sync_dead_letters"
    __table_args__ = (
        Index(
            "uq_marketplace_sync_dead_letters_dead_letter_id",
            "dead_letter_id",
            unique=True,
        ),
        Index(
            "uq_marketplace_sync_dead_letters_key",
            "dead_letter_key",
            unique=True,
        ),
        CheckConstraint(
            "status IN ('OPEN', 'RESOLVED', 'IGNORED')",
            name="ck_marketplace_sync_dead_letters_status",
        ),
        CheckConstraint(
            "retry_count >= 0",
            name="ck_marketplace_sync_dead_letters_retry_count",
        ),
        Index(
            "ix_marketplace_sync_dead_letters_due",
            "status",
            "next_retry_at",
        ),
    )

    id = Column(Integer, primary_key=True)
    dead_letter_id = Column(String, nullable=False)
    dead_letter_key = Column(String, nullable=False)
    account_id = Column(String, nullable=False, index=True)
    sync_run_id = Column(String, index=True)
    marketplace = Column(String, nullable=False, index=True)
    external_event_id = Column(String, index=True)
    event_payload = Column(JSON, nullable=False)
    error_code = Column(String, index=True)
    error_message = Column(Text)
    retry_count = Column(
        Integer,
        nullable=False,
        default=0,
        server_default=text("0"),
    )
    status = Column(
        String,
        nullable=False,
        default="OPEN",
        server_default="OPEN",
        index=True,
    )
    next_retry_at = Column(DateTime, index=True)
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
    resolved_at = Column(DateTime)

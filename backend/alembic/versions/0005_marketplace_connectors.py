"""Add marketplace connector accounts, cursors, and sync runs.

Revision ID: 0005_marketplace_connectors
Revises: 0004_performance_attribution

This migration is strictly additive. It stores credential references only;
raw marketplace credentials are never persisted in these tables. Destructive
downgrade is disabled.
"""

from typing import Sequence
from typing import Union

from alembic import op
import sqlalchemy as sa


revision: str = "0005_marketplace_connectors"
down_revision: Union[str, Sequence[str], None] = "0004_performance_attribution"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


ACCOUNT_COLUMNS = {
    "id",
    "account_id",
    "marketplace",
    "display_name",
    "external_account_id",
    "connector_type",
    "credential_reference",
    "settings_json",
    "status",
    "sync_enabled",
    "sync_interval_minutes",
    "rate_limit_requests",
    "rate_limit_window_seconds",
    "consecutive_failures",
    "last_error_code",
    "last_error_at",
    "last_sync_at",
    "next_sync_at",
    "created_at",
    "updated_at",
}

CURSOR_COLUMNS = {
    "id",
    "account_id",
    "cursor_value",
    "cursor_state",
    "last_event_at",
    "last_snapshot_version",
    "last_successful_sync_at",
    "updated_at",
}

RUN_COLUMNS = {
    "id",
    "sync_run_id",
    "account_id",
    "marketplace",
    "connector_type",
    "trigger_source",
    "dry_run",
    "status",
    "cursor_before",
    "cursor_after",
    "fetched_count",
    "accepted_count",
    "duplicate_count",
    "rejected_count",
    "request_count",
    "rate_limit_remaining",
    "error_code",
    "error_message",
    "details_json",
    "started_at",
    "completed_at",
}

DEAD_LETTER_COLUMNS = {
    "id",
    "dead_letter_id",
    "dead_letter_key",
    "account_id",
    "sync_run_id",
    "marketplace",
    "external_event_id",
    "event_payload",
    "error_code",
    "error_message",
    "retry_count",
    "status",
    "next_retry_at",
    "created_at",
    "updated_at",
    "resolved_at",
}

INDEXES = {
    "marketplace_connector_accounts": {
        "uq_marketplace_connector_accounts_account_id": (["account_id"], True),
        "ix_marketplace_connector_accounts_marketplace": (["marketplace"], False),
        "ix_marketplace_connector_accounts_external_account_id": (["external_account_id"], False),
        "ix_marketplace_connector_accounts_status": (["status"], False),
        "ix_marketplace_connector_accounts_sync_enabled": (["sync_enabled"], False),
        "ix_marketplace_connector_accounts_next_sync_at": (["next_sync_at"], False),
        "ix_marketplace_connector_accounts_due": (["status", "sync_enabled", "next_sync_at"], False),
    },
    "marketplace_sync_cursors": {
        "uq_marketplace_sync_cursors_account_id": (["account_id"], True),
    },
    "marketplace_sync_runs": {
        "uq_marketplace_sync_runs_sync_run_id": (["sync_run_id"], True),
        "ix_marketplace_sync_runs_account_id": (["account_id"], False),
        "ix_marketplace_sync_runs_marketplace": (["marketplace"], False),
        "ix_marketplace_sync_runs_trigger_source": (["trigger_source"], False),
        "ix_marketplace_sync_runs_status": (["status"], False),
        "ix_marketplace_sync_runs_error_code": (["error_code"], False),
        "ix_marketplace_sync_runs_started_at": (["started_at"], False),
        "ix_marketplace_sync_runs_account_started": (["account_id", "started_at"], False),
    },
    "marketplace_sync_dead_letters": {
        "uq_marketplace_sync_dead_letters_dead_letter_id": (["dead_letter_id"], True),
        "uq_marketplace_sync_dead_letters_key": (["dead_letter_key"], True),
        "ix_marketplace_sync_dead_letters_account_id": (["account_id"], False),
        "ix_marketplace_sync_dead_letters_sync_run_id": (["sync_run_id"], False),
        "ix_marketplace_sync_dead_letters_marketplace": (["marketplace"], False),
        "ix_marketplace_sync_dead_letters_external_event_id": (["external_event_id"], False),
        "ix_marketplace_sync_dead_letters_error_code": (["error_code"], False),
        "ix_marketplace_sync_dead_letters_status": (["status"], False),
        "ix_marketplace_sync_dead_letters_next_retry_at": (["next_retry_at"], False),
        "ix_marketplace_sync_dead_letters_due": (["status", "next_retry_at"], False),
    },
}


def _column_names(inspector: sa.Inspector, table_name: str) -> set[str]:
    return {column["name"] for column in inspector.get_columns(table_name)}


def _validate_existing(
    inspector: sa.Inspector,
    table_name: str,
    required_columns: set[str],
) -> None:
    missing = required_columns - _column_names(inspector, table_name)
    if missing:
        raise RuntimeError(
            f"Safety check failed: {table_name} exists but is missing "
            f"required columns: {', '.join(sorted(missing))}."
        )


def _create_missing_indexes(connection, table_name: str) -> None:
    inspector = sa.inspect(connection)
    existing = {
        index["name"]
        for index in inspector.get_indexes(table_name)
        if index.get("name")
    }
    for name, (columns, unique) in INDEXES[table_name].items():
        if name not in existing:
            op.create_index(name, table_name, columns, unique=unique)


def upgrade() -> None:
    connection = op.get_bind()
    inspector = sa.inspect(connection)

    if not inspector.has_table("marketplace_connector_accounts"):
        op.create_table(
            "marketplace_connector_accounts",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("account_id", sa.String(), nullable=False),
            sa.Column("marketplace", sa.String(), nullable=False),
            sa.Column("display_name", sa.String(), nullable=False),
            sa.Column("external_account_id", sa.String(), nullable=True),
            sa.Column("connector_type", sa.String(), nullable=False, server_default="mock"),
            sa.Column("credential_reference", sa.String(), nullable=True),
            sa.Column("settings_json", sa.JSON(), nullable=False),
            sa.Column("status", sa.String(), nullable=False, server_default="ACTIVE"),
            sa.Column("sync_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("sync_interval_minutes", sa.Integer(), nullable=False, server_default=sa.text("60")),
            sa.Column("rate_limit_requests", sa.Integer(), nullable=False, server_default=sa.text("60")),
            sa.Column("rate_limit_window_seconds", sa.Integer(), nullable=False, server_default=sa.text("60")),
            sa.Column("consecutive_failures", sa.Integer(), nullable=False, server_default=sa.text("0")),
            sa.Column("last_error_code", sa.String(), nullable=True),
            sa.Column("last_error_at", sa.DateTime(), nullable=True),
            sa.Column("last_sync_at", sa.DateTime(), nullable=True),
            sa.Column("next_sync_at", sa.DateTime(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
            sa.CheckConstraint("status IN ('ACTIVE', 'DISABLED', 'ERROR')", name="ck_marketplace_connector_accounts_status"),
            sa.CheckConstraint("connector_type IN ('mock', 'api')", name="ck_marketplace_connector_accounts_type"),
            sa.CheckConstraint("sync_interval_minutes >= 1", name="ck_marketplace_connector_accounts_interval"),
            sa.CheckConstraint("rate_limit_requests >= 1", name="ck_marketplace_connector_accounts_rate_limit"),
            sa.CheckConstraint("rate_limit_window_seconds >= 1", name="ck_marketplace_connector_accounts_rate_window"),
            sa.CheckConstraint("consecutive_failures >= 0", name="ck_marketplace_connector_accounts_failures"),
            sa.PrimaryKeyConstraint("id"),
        )
    else:
        _validate_existing(inspector, "marketplace_connector_accounts", ACCOUNT_COLUMNS)

    inspector = sa.inspect(connection)
    if not inspector.has_table("marketplace_sync_cursors"):
        op.create_table(
            "marketplace_sync_cursors",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("account_id", sa.String(), nullable=False),
            sa.Column("cursor_value", sa.String(), nullable=True),
            sa.Column("cursor_state", sa.JSON(), nullable=False),
            sa.Column("last_event_at", sa.DateTime(), nullable=True),
            sa.Column("last_snapshot_version", sa.Integer(), nullable=True),
            sa.Column("last_successful_sync_at", sa.DateTime(), nullable=True),
            sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
            sa.PrimaryKeyConstraint("id"),
        )
    else:
        _validate_existing(inspector, "marketplace_sync_cursors", CURSOR_COLUMNS)

    inspector = sa.inspect(connection)
    if not inspector.has_table("marketplace_sync_runs"):
        op.create_table(
            "marketplace_sync_runs",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("sync_run_id", sa.String(), nullable=False),
            sa.Column("account_id", sa.String(), nullable=False),
            sa.Column("marketplace", sa.String(), nullable=False),
            sa.Column("connector_type", sa.String(), nullable=False),
            sa.Column("trigger_source", sa.String(), nullable=False),
            sa.Column("dry_run", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("status", sa.String(), nullable=False),
            sa.Column("cursor_before", sa.JSON(), nullable=True),
            sa.Column("cursor_after", sa.JSON(), nullable=True),
            sa.Column("fetched_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
            sa.Column("accepted_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
            sa.Column("duplicate_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
            sa.Column("rejected_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
            sa.Column("request_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
            sa.Column("rate_limit_remaining", sa.Integer(), nullable=True),
            sa.Column("error_code", sa.String(), nullable=True),
            sa.Column("error_message", sa.Text(), nullable=True),
            sa.Column("details_json", sa.JSON(), nullable=True),
            sa.Column("started_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
            sa.Column("completed_at", sa.DateTime(), nullable=True),
            sa.CheckConstraint(
                "status IN ('RUNNING', 'SUCCESS', 'PARTIAL', 'FAILED', 'DRY_RUN', 'RATE_LIMITED', 'SKIPPED')",
                name="ck_marketplace_sync_runs_status",
            ),
            sa.CheckConstraint(
                "fetched_count >= 0 AND accepted_count >= 0 AND duplicate_count >= 0 AND rejected_count >= 0 AND request_count >= 0",
                name="ck_marketplace_sync_runs_counts_nonnegative",
            ),
            sa.PrimaryKeyConstraint("id"),
        )
    else:
        _validate_existing(inspector, "marketplace_sync_runs", RUN_COLUMNS)

    inspector = sa.inspect(connection)
    if not inspector.has_table("marketplace_sync_dead_letters"):
        op.create_table(
            "marketplace_sync_dead_letters",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("dead_letter_id", sa.String(), nullable=False),
            sa.Column("dead_letter_key", sa.String(), nullable=False),
            sa.Column("account_id", sa.String(), nullable=False),
            sa.Column("sync_run_id", sa.String(), nullable=True),
            sa.Column("marketplace", sa.String(), nullable=False),
            sa.Column("external_event_id", sa.String(), nullable=True),
            sa.Column("event_payload", sa.JSON(), nullable=False),
            sa.Column("error_code", sa.String(), nullable=True),
            sa.Column("error_message", sa.Text(), nullable=True),
            sa.Column("retry_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
            sa.Column("status", sa.String(), nullable=False, server_default="OPEN"),
            sa.Column("next_retry_at", sa.DateTime(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
            sa.Column("resolved_at", sa.DateTime(), nullable=True),
            sa.CheckConstraint(
                "status IN ('OPEN', 'RESOLVED', 'IGNORED')",
                name="ck_marketplace_sync_dead_letters_status",
            ),
            sa.CheckConstraint(
                "retry_count >= 0",
                name="ck_marketplace_sync_dead_letters_retry_count",
            ),
            sa.PrimaryKeyConstraint("id"),
        )
    else:
        _validate_existing(
            inspector, "marketplace_sync_dead_letters", DEAD_LETTER_COLUMNS
        )

    for table_name in INDEXES:
        _create_missing_indexes(connection, table_name)


def downgrade() -> None:
    raise RuntimeError(
        "Destructive downgrade is disabled. Restore a verified backup instead."
    )

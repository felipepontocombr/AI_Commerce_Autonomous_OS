"""Add performance ingestion, deduplication, and creative attribution.

Revision ID: 0004_performance_attribution
Revises: 0003_product_persistence

The migration is strictly additive. Historical creative performance rows remain
valid because all attribution columns are nullable. Destructive downgrade is
disabled.
"""

from typing import Sequence
from typing import Union

from alembic import op
import sqlalchemy as sa


revision: str = "0004_performance_attribution"
down_revision: Union[str, Sequence[str], None] = "0003_product_persistence"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


CREATIVE_ATTRIBUTION_COLUMNS = {
    "workflow_run_id",
    "publication_queue_id",
    "publication_execution_id",
    "product_version",
    "ingestion_id",
    "external_event_id",
    "source",
    "metric_mode",
    "event_occurred_at",
}

INGESTION_COLUMNS = {
    "id",
    "ingestion_id",
    "event_key",
    "payload_hash",
    "external_event_id",
    "source",
    "source_account",
    "marketplace",
    "metric_mode",
    "status",
    "sync_status",
    "retry_count",
    "sku",
    "workflow_run_id",
    "publication_queue_id",
    "publication_execution_id",
    "product_version",
    "creative_performance_id",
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
    "received_at",
    "processed_at",
    "duplicate_of_ingestion_id",
    "error_code",
    "error_message",
    "raw_payload",
    "metadata_json",
}

REGISTRY_COLUMNS = {
    "id",
    "event_key",
    "accepted_payload_hash",
    "source",
    "source_account",
    "marketplace",
    "external_event_id",
    "accepted_ingestion_id",
    "creative_performance_id",
    "attempt_count",
    "created_at",
    "last_seen_at",
}


INDEXES = {
    "creative_performance_history": {
        "ix_creative_performance_history_workflow_run_id": (
            ["workflow_run_id"],
            False,
        ),
        "ix_creative_performance_history_publication_queue_id": (
            ["publication_queue_id"],
            False,
        ),
        "ix_creative_performance_history_publication_execution_id": (
            ["publication_execution_id"],
            False,
        ),
        "uq_creative_performance_ingestion_id": (["ingestion_id"], True),
        "ix_creative_performance_history_external_event_id": (
            ["external_event_id"],
            False,
        ),
        "ix_creative_performance_history_source": (["source"], False),
    },
    "performance_ingestion_history": {
        "uq_performance_ingestion_ingestion_id": (
            ["ingestion_id"],
            True,
        ),
        "ix_performance_ingestion_history_event_key": (
            ["event_key"],
            False,
        ),
        "ix_performance_ingestion_history_payload_hash": (
            ["payload_hash"],
            False,
        ),
        "ix_performance_ingestion_history_external_event_id": (
            ["external_event_id"],
            False,
        ),
        "ix_performance_ingestion_history_source": (["source"], False),
        "ix_performance_ingestion_history_marketplace": (
            ["marketplace"],
            False,
        ),
        "ix_performance_ingestion_history_status": (["status"], False),
        "ix_performance_ingestion_history_sync_status": (
            ["sync_status"],
            False,
        ),
        "ix_performance_ingestion_history_sku": (["sku"], False),
        "ix_performance_ingestion_history_workflow_run_id": (
            ["workflow_run_id"],
            False,
        ),
        "ix_performance_ingestion_history_publication_queue_id": (
            ["publication_queue_id"],
            False,
        ),
        "ix_performance_ingestion_history_publication_execution_id": (
            ["publication_execution_id"],
            False,
        ),
        "ix_performance_ingestion_history_creative_performance_id": (
            ["creative_performance_id"],
            False,
        ),
        "ix_performance_ingestion_history_attribution_key": (
            ["attribution_key"],
            False,
        ),
        "ix_performance_ingestion_history_received_at": (
            ["received_at"],
            False,
        ),
        "ix_performance_ingestion_history_duplicate_of_ingestion_id": (
            ["duplicate_of_ingestion_id"],
            False,
        ),
        "ix_performance_ingestion_history_error_code": (
            ["error_code"],
            False,
        ),
        "ix_performance_ingestion_event_status": (
            ["event_key", "status"],
            False,
        ),
        "ix_performance_ingestion_attribution_created": (
            ["attribution_key", "received_at"],
            False,
        ),
        "ix_performance_ingestion_sku_marketplace_created": (
            ["sku", "marketplace", "received_at"],
            False,
        ),
    },
    "performance_event_registry": {
        "uq_performance_event_registry_event_key": (["event_key"], True),
        "uq_performance_event_registry_ingestion_id": (
            ["accepted_ingestion_id"],
            True,
        ),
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


def _add_column_if_missing(connection, table_name: str, column: sa.Column):
    inspector = sa.inspect(connection)
    if column.name not in _column_names(inspector, table_name):
        op.add_column(table_name, column)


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

    for column in (
        sa.Column("workflow_run_id", sa.String(), nullable=True),
        sa.Column("publication_queue_id", sa.Integer(), nullable=True),
        sa.Column("publication_execution_id", sa.Integer(), nullable=True),
        sa.Column("product_version", sa.Integer(), nullable=True),
        sa.Column("ingestion_id", sa.String(), nullable=True),
        sa.Column("external_event_id", sa.String(), nullable=True),
        sa.Column("source", sa.String(), nullable=True),
        sa.Column("metric_mode", sa.String(), nullable=True),
        sa.Column("event_occurred_at", sa.DateTime(), nullable=True),
    ):
        _add_column_if_missing(
            connection,
            "creative_performance_history",
            column,
        )

    inspector = sa.inspect(connection)
    if not inspector.has_table("performance_ingestion_history"):
        op.create_table(
            "performance_ingestion_history",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("ingestion_id", sa.String(), nullable=False),
            sa.Column("event_key", sa.String(), nullable=False),
            sa.Column("payload_hash", sa.String(), nullable=False),
            sa.Column("external_event_id", sa.String(), nullable=True),
            sa.Column("source", sa.String(), nullable=True),
            sa.Column("source_account", sa.String(), nullable=True),
            sa.Column("marketplace", sa.String(), nullable=True),
            sa.Column("metric_mode", sa.String(), nullable=True),
            sa.Column("status", sa.String(), nullable=False),
            sa.Column("sync_status", sa.String(), nullable=False),
            sa.Column(
                "retry_count",
                sa.Integer(),
                nullable=False,
                server_default=sa.text("0"),
            ),
            sa.Column("sku", sa.String(), nullable=True),
            sa.Column("workflow_run_id", sa.String(), nullable=True),
            sa.Column("publication_queue_id", sa.Integer(), nullable=True),
            sa.Column(
                "publication_execution_id",
                sa.Integer(),
                nullable=True,
            ),
            sa.Column("product_version", sa.Integer(), nullable=True),
            sa.Column("creative_performance_id", sa.Integer(), nullable=True),
            sa.Column("creative_type", sa.String(), nullable=True),
            sa.Column("hook", sa.Text(), nullable=True),
            sa.Column("attribution_key", sa.String(), nullable=True),
            sa.Column("attribution_method", sa.String(), nullable=True),
            sa.Column("attribution_confidence", sa.Float(), nullable=True),
            sa.Column("attribution_warnings", sa.JSON(), nullable=True),
            sa.Column("views", sa.BigInteger(), nullable=True),
            sa.Column("clicks", sa.BigInteger(), nullable=True),
            sa.Column("sales", sa.BigInteger(), nullable=True),
            sa.Column("delta_views", sa.BigInteger(), nullable=True),
            sa.Column("delta_clicks", sa.BigInteger(), nullable=True),
            sa.Column("delta_sales", sa.BigInteger(), nullable=True),
            sa.Column("conversion_rate", sa.Float(), nullable=True),
            sa.Column("snapshot_version", sa.Integer(), nullable=True),
            sa.Column("collection_window_start", sa.DateTime(), nullable=True),
            sa.Column("collection_window_end", sa.DateTime(), nullable=True),
            sa.Column("event_occurred_at", sa.DateTime(), nullable=True),
            sa.Column(
                "received_at",
                sa.DateTime(),
                nullable=False,
                server_default=sa.func.now(),
            ),
            sa.Column("processed_at", sa.DateTime(), nullable=True),
            sa.Column("duplicate_of_ingestion_id", sa.String(), nullable=True),
            sa.Column("error_code", sa.String(), nullable=True),
            sa.Column("error_message", sa.Text(), nullable=True),
            sa.Column("raw_payload", sa.JSON(), nullable=True),
            sa.Column("metadata_json", sa.JSON(), nullable=True),
            sa.CheckConstraint(
                "status IN ('ACCEPTED', 'DUPLICATE', 'REJECTED')",
                name="ck_performance_ingestion_status",
            ),
            sa.CheckConstraint(
                "metric_mode IS NULL OR metric_mode IN ('incremental', 'cumulative')",
                name="ck_performance_ingestion_metric_mode",
            ),
            sa.CheckConstraint(
                "attribution_confidence IS NULL OR "
                "(attribution_confidence >= 0 AND attribution_confidence <= 1)",
                name="ck_performance_ingestion_attribution_confidence",
            ),
            sa.CheckConstraint(
                "retry_count >= 0",
                name="ck_performance_ingestion_retry_count_nonnegative",
            ),
            sa.PrimaryKeyConstraint(
                "id",
                name="performance_ingestion_history_pkey",
            ),
        )
    else:
        _validate_existing(
            inspector,
            "performance_ingestion_history",
            INGESTION_COLUMNS,
        )

    inspector = sa.inspect(connection)
    if not inspector.has_table("performance_event_registry"):
        op.create_table(
            "performance_event_registry",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("event_key", sa.String(), nullable=False),
            sa.Column("accepted_payload_hash", sa.String(), nullable=False),
            sa.Column("source", sa.String(), nullable=False),
            sa.Column("source_account", sa.String(), nullable=True),
            sa.Column("marketplace", sa.String(), nullable=False),
            sa.Column("external_event_id", sa.String(), nullable=False),
            sa.Column("accepted_ingestion_id", sa.String(), nullable=False),
            sa.Column("creative_performance_id", sa.Integer(), nullable=True),
            sa.Column(
                "attempt_count",
                sa.Integer(),
                nullable=False,
                server_default=sa.text("1"),
            ),
            sa.Column(
                "created_at",
                sa.DateTime(),
                nullable=False,
                server_default=sa.func.now(),
            ),
            sa.Column(
                "last_seen_at",
                sa.DateTime(),
                nullable=False,
                server_default=sa.func.now(),
            ),
            sa.CheckConstraint(
                "attempt_count >= 1",
                name="ck_performance_event_registry_attempt_count_positive",
            ),
            sa.PrimaryKeyConstraint(
                "id",
                name="performance_event_registry_pkey",
            ),
        )
    else:
        _validate_existing(
            inspector,
            "performance_event_registry",
            REGISTRY_COLUMNS,
        )

    for table_name in INDEXES:
        _create_missing_indexes(connection, table_name)


def downgrade() -> None:
    raise RuntimeError(
        "Destructive downgrade disabled: performance events, attribution, "
        "deduplication registry, and Creative Memory lineage must never be "
        "removed automatically."
    )

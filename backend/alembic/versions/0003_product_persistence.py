"""Add persistent products and idempotent workflow execution history.

Revision ID: 0003_product_persistence
Revises: 0002_creative_memory

This migration is strictly additive. Existing rows are preserved, new columns
are nullable on historical records, and destructive downgrade is disabled.
"""

from typing import Sequence
from typing import Union

from alembic import op
import sqlalchemy as sa


revision: str = "0003_product_persistence"
down_revision: Union[str, Sequence[str], None] = "0002_creative_memory"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


PRODUCT_COLUMNS = {
    "id",
    "sku",
    "name",
    "category",
    "brand",
    "cost",
    "price",
    "stock",
    "margin",
    "ai_status",
    "status",
    "version",
    "created_at",
    "updated_at",
    "last_workflow_at",
}

WORKFLOW_COLUMNS = {
    "id",
    "run_id",
    "idempotency_key",
    "request_hash",
    "sku",
    "product_version",
    "status",
    "current_stage",
    "request_payload",
    "result_payload",
    "error_message",
    "created_at",
    "updated_at",
    "completed_at",
}

INDEXES = {
    "products": {
        "ix_products_sku": (["sku"], False),
        "uq_products_sku": (["sku"], True),
        "ix_products_category": (["category"], False),
        "ix_products_status": (["status"], False),
        "ix_products_updated_at": (["updated_at"], False),
    },
    "workflow_execution_history": {
        "ix_workflow_execution_history_run_id": (["run_id"], False),
        "uq_workflow_execution_run_id": (["run_id"], True),
        "ix_workflow_execution_history_idempotency_key": (
            ["idempotency_key"],
            False,
        ),
        "uq_workflow_execution_idempotency_key": (
            ["idempotency_key"],
            True,
        ),
        "ix_workflow_execution_history_sku": (["sku"], False),
        "ix_workflow_execution_history_status": (["status"], False),
        "ix_workflow_execution_history_created_at": (
            ["created_at"],
            False,
        ),
    },
    "ai_decision_history": {
        "ix_ai_decision_history_workflow_run_id": (
            ["workflow_run_id"],
            False,
        ),
    },
    "publication_queue": {
        "ix_publication_queue_workflow_run_id": (
            ["workflow_run_id"],
            False,
        ),
        "uq_publication_queue_workflow_run_id": (
            ["workflow_run_id"],
            True,
        ),
    },
    "publication_execution_history": {
        "ix_publication_execution_history_workflow_run_id": (
            ["workflow_run_id"],
            False,
        ),
        "ix_publication_execution_history_publication_queue_id": (
            ["publication_queue_id"],
            False,
        ),
    },
}


def _columns(inspector: sa.Inspector, table_name: str) -> set[str]:
    return {
        column["name"]
        for column in inspector.get_columns(table_name)
    }


def _validate_existing_table(
    inspector: sa.Inspector,
    table_name: str,
    required_columns: set[str],
) -> None:
    missing = required_columns - _columns(inspector, table_name)
    if missing:
        raise RuntimeError(
            f"Safety check failed: {table_name} exists but is missing "
            f"required columns: {', '.join(sorted(missing))}."
        )


def _add_column_if_missing(
    connection,
    table_name: str,
    column: sa.Column,
) -> None:
    inspector = sa.inspect(connection)
    if column.name not in _columns(inspector, table_name):
        op.add_column(table_name, column)


def _create_missing_indexes(connection, table_name: str) -> None:
    inspector = sa.inspect(connection)
    existing = {
        index["name"]
        for index in inspector.get_indexes(table_name)
        if index.get("name")
    }

    for index_name, (columns, unique) in INDEXES[table_name].items():
        if index_name not in existing:
            op.create_index(
                index_name,
                table_name,
                columns,
                unique=unique,
            )


def upgrade() -> None:
    connection = op.get_bind()
    inspector = sa.inspect(connection)

    if not inspector.has_table("products"):
        op.create_table(
            "products",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("sku", sa.String(), nullable=False),
            sa.Column("name", sa.String(), nullable=False),
            sa.Column("category", sa.String(), nullable=False),
            sa.Column("brand", sa.String(), nullable=False),
            sa.Column("cost", sa.Float(), nullable=False),
            sa.Column("price", sa.Float(), nullable=False),
            sa.Column("stock", sa.Integer(), nullable=False),
            sa.Column("margin", sa.Float(), nullable=False),
            sa.Column("ai_status", sa.String(), nullable=False),
            sa.Column("status", sa.String(), nullable=False),
            sa.Column(
                "version",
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
                "updated_at",
                sa.DateTime(),
                nullable=False,
                server_default=sa.func.now(),
            ),
            sa.Column("last_workflow_at", sa.DateTime(), nullable=True),
            sa.CheckConstraint(
                "cost >= 0",
                name="ck_products_cost_nonnegative",
            ),
            sa.CheckConstraint(
                "price > 0",
                name="ck_products_price_positive",
            ),
            sa.CheckConstraint(
                "stock >= 0",
                name="ck_products_stock_nonnegative",
            ),
            sa.CheckConstraint(
                "version >= 1",
                name="ck_products_version_positive",
            ),
            sa.PrimaryKeyConstraint("id", name="products_pkey"),
        )
    else:
        _validate_existing_table(inspector, "products", PRODUCT_COLUMNS)

    inspector = sa.inspect(connection)
    if not inspector.has_table("workflow_execution_history"):
        op.create_table(
            "workflow_execution_history",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("run_id", sa.String(), nullable=False),
            sa.Column("idempotency_key", sa.String(), nullable=True),
            sa.Column("request_hash", sa.String(), nullable=False),
            sa.Column("sku", sa.String(), nullable=False),
            sa.Column("product_version", sa.Integer(), nullable=True),
            sa.Column("status", sa.String(), nullable=False),
            sa.Column("current_stage", sa.String(), nullable=False),
            sa.Column("request_payload", sa.JSON(), nullable=True),
            sa.Column("result_payload", sa.JSON(), nullable=True),
            sa.Column("error_message", sa.Text(), nullable=True),
            sa.Column(
                "created_at",
                sa.DateTime(),
                nullable=False,
                server_default=sa.func.now(),
            ),
            sa.Column(
                "updated_at",
                sa.DateTime(),
                nullable=False,
                server_default=sa.func.now(),
            ),
            sa.Column("completed_at", sa.DateTime(), nullable=True),
            sa.PrimaryKeyConstraint(
                "id",
                name="workflow_execution_history_pkey",
            ),
        )
    else:
        _validate_existing_table(
            inspector,
            "workflow_execution_history",
            WORKFLOW_COLUMNS,
        )

    _add_column_if_missing(
        connection,
        "ai_decision_history",
        sa.Column("workflow_run_id", sa.String(), nullable=True),
    )
    _add_column_if_missing(
        connection,
        "ai_decision_history",
        sa.Column("product_version", sa.Integer(), nullable=True),
    )
    _add_column_if_missing(
        connection,
        "publication_queue",
        sa.Column("workflow_run_id", sa.String(), nullable=True),
    )
    _add_column_if_missing(
        connection,
        "publication_queue",
        sa.Column("product_version", sa.Integer(), nullable=True),
    )
    _add_column_if_missing(
        connection,
        "publication_execution_history",
        sa.Column("workflow_run_id", sa.String(), nullable=True),
    )
    _add_column_if_missing(
        connection,
        "publication_execution_history",
        sa.Column("publication_queue_id", sa.Integer(), nullable=True),
    )
    _add_column_if_missing(
        connection,
        "publication_execution_history",
        sa.Column("product_version", sa.Integer(), nullable=True),
    )

    for table_name in INDEXES:
        _create_missing_indexes(connection, table_name)


def downgrade() -> None:
    raise RuntimeError(
        "Destructive downgrade disabled: persisted products, workflow "
        "history, and traceability columns must never be removed "
        "automatically."
    )

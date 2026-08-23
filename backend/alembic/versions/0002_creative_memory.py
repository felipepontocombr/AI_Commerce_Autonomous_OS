"""Add Creative Memory performance storage.

Revision ID: 0002_creative_memory
Revises: 0001_core_baseline

This migration is additive. It creates the table only when it is absent and
never deletes existing data or structures.
"""

from typing import Sequence
from typing import Union

from alembic import op
import sqlalchemy as sa


revision: str = "0002_creative_memory"
down_revision: Union[str, Sequence[str], None] = "0001_core_baseline"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


TABLE_NAME = "creative_performance_history"
REQUIRED_COLUMNS = {
    "id",
    "sku",
    "marketplace",
    "creative_type",
    "hook",
    "views",
    "clicks",
    "sales",
    "conversion_rate",
    "created_at",
}

INDEXES = {
    "ix_creative_performance_history_sku": ["sku"],
    "ix_creative_performance_history_marketplace": ["marketplace"],
    "ix_creative_performance_history_creative_type": ["creative_type"],
    "ix_creative_performance_history_created_at": ["created_at"],
    "ix_creative_performance_sku_marketplace_created_at": [
        "sku",
        "marketplace",
        "created_at",
    ],
}


def _validate_existing_table(inspector: sa.Inspector) -> None:
    existing_columns = {
        column["name"]
        for column in inspector.get_columns(TABLE_NAME)
    }
    missing_columns = REQUIRED_COLUMNS - existing_columns

    if missing_columns:
        missing = ", ".join(sorted(missing_columns))
        raise RuntimeError(
            f"Safety check failed: {TABLE_NAME} already exists but is "
            f"missing required columns: {missing}. No change was applied."
        )


def _create_missing_indexes(inspector: sa.Inspector) -> None:
    existing_indexes = {
        index["name"]
        for index in inspector.get_indexes(TABLE_NAME)
        if index.get("name")
    }

    for index_name, columns in INDEXES.items():
        if index_name not in existing_indexes:
            op.create_index(
                index_name,
                TABLE_NAME,
                columns,
                unique=False,
            )


def upgrade() -> None:
    connection = op.get_bind()
    inspector = sa.inspect(connection)

    if not inspector.has_table(TABLE_NAME):
        op.create_table(
            TABLE_NAME,
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("sku", sa.String(), nullable=False),
            sa.Column("marketplace", sa.String(), nullable=False),
            sa.Column("creative_type", sa.String(), nullable=False),
            sa.Column("hook", sa.Text(), nullable=False),
            sa.Column(
                "views",
                sa.BigInteger(),
                nullable=False,
                server_default=sa.text("0"),
            ),
            sa.Column(
                "clicks",
                sa.BigInteger(),
                nullable=False,
                server_default=sa.text("0"),
            ),
            sa.Column(
                "sales",
                sa.BigInteger(),
                nullable=False,
                server_default=sa.text("0"),
            ),
            sa.Column(
                "conversion_rate",
                sa.Float(),
                nullable=False,
                server_default=sa.text("0"),
            ),
            sa.Column(
                "created_at",
                sa.DateTime(),
                nullable=False,
                server_default=sa.func.now(),
            ),
            sa.CheckConstraint(
                "views >= 0",
                name="ck_creative_performance_views_nonnegative",
            ),
            sa.CheckConstraint(
                "clicks >= 0",
                name="ck_creative_performance_clicks_nonnegative",
            ),
            sa.CheckConstraint(
                "sales >= 0",
                name="ck_creative_performance_sales_nonnegative",
            ),
            sa.CheckConstraint(
                "clicks <= views",
                name="ck_creative_performance_clicks_le_views",
            ),
            sa.CheckConstraint(
                "sales <= clicks",
                name="ck_creative_performance_sales_le_clicks",
            ),
            sa.CheckConstraint(
                "conversion_rate >= 0 AND conversion_rate <= 100",
                name="ck_creative_performance_conversion_range",
            ),
            sa.PrimaryKeyConstraint(
                "id",
                name="creative_performance_history_pkey",
            ),
        )

        inspector = sa.inspect(connection)
    else:
        _validate_existing_table(inspector)

    _create_missing_indexes(inspector)


def downgrade() -> None:
    raise RuntimeError(
        "Destructive downgrade disabled: creative performance history and "
        "its data must never be removed automatically."
    )

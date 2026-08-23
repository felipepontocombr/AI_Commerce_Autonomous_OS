"""Create the original AI Commerce database baseline.

Revision ID: 0001_core_baseline
Revises: None

Existing installations are stamped at this revision only after the migration
runner verifies that all original tables and required columns are present.
Fresh databases execute this migration normally.
"""

from typing import Sequence
from typing import Union

from alembic import op
import sqlalchemy as sa


revision: str = "0001_core_baseline"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "publication_queue",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("sku", sa.String(), nullable=False),
        sa.Column("title", sa.String(), nullable=False),
        sa.Column("status", sa.String(), nullable=True),
        sa.Column("priority", sa.Integer(), nullable=True),
        sa.Column("queue_position", sa.Integer(), nullable=True),
        sa.Column("delay_minutes", sa.Integer(), nullable=True),
        sa.Column("scheduled_at", sa.DateTime(), nullable=True),
        sa.Column("metadata_json", sa.JSON(), nullable=True),
        sa.PrimaryKeyConstraint("id", name="publication_queue_pkey"),
    )
    op.create_index(
        "ix_publication_queue_id",
        "publication_queue",
        ["id"],
        unique=False,
    )
    op.create_index(
        "ix_publication_queue_sku",
        "publication_queue",
        ["sku"],
        unique=False,
    )

    op.create_table(
        "publication_execution_history",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("sku", sa.String(), nullable=False),
        sa.Column("marketplace", sa.String(), nullable=False),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("execution_time", sa.DateTime(), nullable=True),
        sa.Column("result_json", sa.JSON(), nullable=True),
        sa.PrimaryKeyConstraint(
            "id",
            name="publication_execution_history_pkey",
        ),
    )
    op.create_index(
        "ix_publication_execution_history_id",
        "publication_execution_history",
        ["id"],
        unique=False,
    )
    op.create_index(
        "ix_publication_execution_history_sku",
        "publication_execution_history",
        ["sku"],
        unique=False,
    )

    op.create_table(
        "ai_decision_history",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("sku", sa.String(), nullable=False),
        sa.Column("decision_type", sa.String(), nullable=False),
        sa.Column("source", sa.String(), nullable=False),
        sa.Column("decision_data", sa.JSON(), nullable=True),
        sa.Column("reason", sa.String(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id", name="ai_decision_history_pkey"),
    )
    op.create_index(
        "ix_ai_decision_history_id",
        "ai_decision_history",
        ["id"],
        unique=False,
    )
    op.create_index(
        "ix_ai_decision_history_sku",
        "ai_decision_history",
        ["sku"],
        unique=False,
    )


def downgrade() -> None:
    raise RuntimeError(
        "Destructive downgrade disabled: the original AI Commerce tables "
        "must never be removed automatically."
    )

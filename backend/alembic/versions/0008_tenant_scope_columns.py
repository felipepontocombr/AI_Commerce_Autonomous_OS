"""Add nullable tenant ownership columns to business tables.

Revision ID: 0008_tenant_scope_columns
Revises: 0007_identity_tenancy

Phase 1 of tenant isolation. Historical rows remain untouched with
organization_id = NULL. New authenticated writes are tenant-owned by the
application session guard. Legacy backfill is intentionally deferred.
"""

from alembic import op
import sqlalchemy as sa


revision = "0008_tenant_scope_columns"
down_revision = "0007_identity_tenancy"
branch_labels = None
depends_on = None


TENANT_TABLES = (
    "products",
    "workflow_execution_history",
    "ai_decision_history",
    "publication_queue",
    "publication_execution_history",
    "creative_performance_history",
    "performance_ingestion_history",
    "performance_event_registry",
    "marketplace_connector_accounts",
    "marketplace_sync_cursors",
    "marketplace_sync_runs",
    "marketplace_sync_dead_letters",
    "marketplace_oauth_sessions",
    "marketplace_listing_mappings",
)


def _fk_name(table_name: str) -> str:
    return f"fk_{table_name}_organization_id_organizations"


def _index_name(table_name: str) -> str:
    return f"ix_{table_name}_organization_id"


def upgrade() -> None:
    for table_name in TENANT_TABLES:
        # batch_alter_table uses normal ALTER TABLE on PostgreSQL and safely
        # rebuilds the table on SQLite test databases where ADD CONSTRAINT is
        # not supported directly.
        with op.batch_alter_table(table_name) as batch:
            batch.add_column(
                sa.Column("organization_id", sa.String(length=128), nullable=True)
            )
            batch.create_foreign_key(
                _fk_name(table_name),
                "organizations",
                ["organization_id"],
                ["organization_id"],
            )
            batch.create_index(
                _index_name(table_name),
                ["organization_id"],
                unique=False,
            )


def downgrade() -> None:
    # Defined for Alembic completeness only. Operational project policy forbids
    # downgrading applied migrations without explicit recovery approval.
    for table_name in reversed(TENANT_TABLES):
        with op.batch_alter_table(table_name) as batch:
            batch.drop_index(_index_name(table_name))
            batch.drop_constraint(_fk_name(table_name), type_="foreignkey")
            batch.drop_column("organization_id")

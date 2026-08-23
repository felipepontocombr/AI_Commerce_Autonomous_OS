"""Add encrypted runtime secrets and live connector foundations.

Revision ID: 0006_marketplace_oauth
Revises: 0005_marketplace_connectors

This migration is strictly additive. It creates encrypted secret records,
OAuth session foundations, and listing lineage mappings. No plaintext secret
column exists. Destructive downgrade is disabled.
"""

from typing import Sequence
from typing import Union

from alembic import op
import sqlalchemy as sa


revision: str = "0006_marketplace_oauth"
down_revision: Union[str, Sequence[str], None] = "0005_marketplace_connectors"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


RUNTIME_SECRET_COLUMNS = {
    "id",
    "secret_reference",
    "provider",
    "ciphertext",
    "nonce",
    "key_id",
    "version",
    "status",
    "created_at",
    "updated_at",
    "rotated_at",
    "deleted_at",
}

OAUTH_SESSION_COLUMNS = {
    "id",
    "oauth_session_id",
    "marketplace",
    "state_hash",
    "pkce_secret_reference",
    "redirect_uri_hash",
    "status",
    "expires_at",
    "used_at",
    "error_code",
    "created_at",
    "updated_at",
}

LISTING_MAPPING_COLUMNS = {
    "id",
    "mapping_id",
    "account_id",
    "marketplace",
    "external_listing_id",
    "sku",
    "workflow_run_id",
    "publication_queue_id",
    "publication_execution_id",
    "product_version",
    "status",
    "metadata_json",
    "created_at",
    "updated_at",
}

INDEXES = {
    "runtime_secret_records": {
        "uq_runtime_secret_records_reference": (["secret_reference"], True),
        "ix_runtime_secret_records_key_id": (["key_id"], False),
        "ix_runtime_secret_records_status": (["status"], False),
        "ix_runtime_secret_records_status_key": (
            ["status", "key_id"],
            False,
        ),
    },
    "marketplace_oauth_sessions": {
        "uq_marketplace_oauth_sessions_session_id": (
            ["oauth_session_id"],
            True,
        ),
        "uq_marketplace_oauth_sessions_state_hash": (
            ["state_hash"],
            True,
        ),
        "ix_marketplace_oauth_sessions_marketplace": (
            ["marketplace"],
            False,
        ),
        "ix_marketplace_oauth_sessions_status": (["status"], False),
        "ix_marketplace_oauth_sessions_expires_at": (
            ["expires_at"],
            False,
        ),
        "ix_marketplace_oauth_sessions_error_code": (
            ["error_code"],
            False,
        ),
        "ix_marketplace_oauth_sessions_due": (
            ["status", "expires_at"],
            False,
        ),
    },
    "marketplace_listing_mappings": {
        "uq_marketplace_listing_mappings_mapping_id": (
            ["mapping_id"],
            True,
        ),
        "uq_marketplace_listing_mappings_account_listing": (
            ["account_id", "external_listing_id"],
            True,
        ),
        "ix_marketplace_listing_mappings_account_id": (
            ["account_id"],
            False,
        ),
        "ix_marketplace_listing_mappings_marketplace": (
            ["marketplace"],
            False,
        ),
        "ix_marketplace_listing_mappings_external_listing_id": (
            ["external_listing_id"],
            False,
        ),
        "ix_marketplace_listing_mappings_sku": (["sku"], False),
        "ix_marketplace_listing_mappings_workflow_run_id": (
            ["workflow_run_id"],
            False,
        ),
        "ix_marketplace_listing_mappings_publication_queue_id": (
            ["publication_queue_id"],
            False,
        ),
        "ix_marketplace_listing_mappings_publication_execution_id": (
            ["publication_execution_id"],
            False,
        ),
        "ix_marketplace_listing_mappings_status": (["status"], False),
        "ix_marketplace_listing_mappings_account_status": (
            ["account_id", "status"],
            False,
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

    if not inspector.has_table("runtime_secret_records"):
        op.create_table(
            "runtime_secret_records",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("secret_reference", sa.String(length=255), nullable=False),
            sa.Column(
                "provider",
                sa.String(length=64),
                nullable=False,
                server_default="database_aesgcm",
            ),
            sa.Column("ciphertext", sa.Text(), nullable=False),
            sa.Column("nonce", sa.String(length=64), nullable=False),
            sa.Column("key_id", sa.String(length=128), nullable=False),
            sa.Column(
                "version",
                sa.Integer(),
                nullable=False,
                server_default=sa.text("1"),
            ),
            sa.Column(
                "status",
                sa.String(length=32),
                nullable=False,
                server_default="ACTIVE",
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
            sa.Column("rotated_at", sa.DateTime(), nullable=True),
            sa.Column("deleted_at", sa.DateTime(), nullable=True),
            sa.CheckConstraint(
                "provider IN ('database_aesgcm')",
                name="ck_runtime_secret_records_provider",
            ),
            sa.CheckConstraint(
                "status IN ('ACTIVE', 'DELETED')",
                name="ck_runtime_secret_records_status",
            ),
            sa.CheckConstraint(
                "version >= 1",
                name="ck_runtime_secret_records_version_positive",
            ),
            sa.PrimaryKeyConstraint("id"),
        )
    else:
        _validate_existing(
            inspector,
            "runtime_secret_records",
            RUNTIME_SECRET_COLUMNS,
        )

    inspector = sa.inspect(connection)
    if not inspector.has_table("marketplace_oauth_sessions"):
        op.create_table(
            "marketplace_oauth_sessions",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("oauth_session_id", sa.String(length=128), nullable=False),
            sa.Column("marketplace", sa.String(length=64), nullable=False),
            sa.Column("state_hash", sa.String(length=128), nullable=False),
            sa.Column(
                "pkce_secret_reference",
                sa.String(length=255),
                nullable=True,
            ),
            sa.Column(
                "redirect_uri_hash",
                sa.String(length=128),
                nullable=False,
            ),
            sa.Column(
                "status",
                sa.String(length=32),
                nullable=False,
                server_default="PENDING",
            ),
            sa.Column("expires_at", sa.DateTime(), nullable=False),
            sa.Column("used_at", sa.DateTime(), nullable=True),
            sa.Column("error_code", sa.String(length=128), nullable=True),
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
            sa.CheckConstraint(
                "status IN ('PENDING', 'USED', 'EXPIRED', 'FAILED', 'CANCELLED')",
                name="ck_marketplace_oauth_sessions_status",
            ),
            sa.PrimaryKeyConstraint("id"),
        )
    else:
        _validate_existing(
            inspector,
            "marketplace_oauth_sessions",
            OAUTH_SESSION_COLUMNS,
        )

    inspector = sa.inspect(connection)
    if not inspector.has_table("marketplace_listing_mappings"):
        op.create_table(
            "marketplace_listing_mappings",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("mapping_id", sa.String(length=128), nullable=False),
            sa.Column("account_id", sa.String(length=128), nullable=False),
            sa.Column("marketplace", sa.String(length=64), nullable=False),
            sa.Column(
                "external_listing_id",
                sa.String(length=255),
                nullable=False,
            ),
            sa.Column("sku", sa.String(length=255), nullable=False),
            sa.Column("workflow_run_id", sa.String(length=255), nullable=False),
            sa.Column("publication_queue_id", sa.Integer(), nullable=False),
            sa.Column("publication_execution_id", sa.Integer(), nullable=True),
            sa.Column("product_version", sa.Integer(), nullable=False),
            sa.Column(
                "status",
                sa.String(length=32),
                nullable=False,
                server_default="ACTIVE",
            ),
            sa.Column("metadata_json", sa.JSON(), nullable=False),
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
            sa.CheckConstraint(
                "status IN ('ACTIVE', 'DISABLED', 'ERROR')",
                name="ck_marketplace_listing_mappings_status",
            ),
            sa.CheckConstraint(
                "product_version >= 1",
                name="ck_marketplace_listing_mappings_product_version_positive",
            ),
            sa.PrimaryKeyConstraint("id"),
        )
    else:
        _validate_existing(
            inspector,
            "marketplace_listing_mappings",
            LISTING_MAPPING_COLUMNS,
        )

    for table_name in INDEXES:
        _create_missing_indexes(connection, table_name)


def downgrade() -> None:
    raise RuntimeError(
        "Destructive downgrade is disabled. Restore a verified backup instead."
    )

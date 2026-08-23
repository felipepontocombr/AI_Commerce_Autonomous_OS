"""Add SaaS identity, organization membership and revocable sessions.

Revision ID: 0007_identity_tenancy
Revises: 0006_marketplace_oauth

Strictly additive migration. Existing commerce tables and OAuth structures are
not changed. Destructive downgrade is disabled.
"""

from typing import Sequence
from typing import Union

from alembic import op
import sqlalchemy as sa


revision: str = "0007_identity_tenancy"
down_revision: Union[str, Sequence[str], None] = "0006_marketplace_oauth"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


EXPECTED_COLUMNS = {
    "users": {
        "id", "user_id", "email", "password_hash", "full_name", "status",
        "email_verified", "created_at", "updated_at", "last_login_at",
    },
    "organizations": {
        "id", "organization_id", "name", "slug", "status", "created_at",
        "updated_at",
    },
    "organization_members": {
        "id", "member_id", "organization_id", "user_id", "role", "status",
        "created_at", "updated_at",
    },
    "user_sessions": {
        "id", "session_id", "user_id", "refresh_token_hash", "status",
        "expires_at", "last_seen_at", "revoked_at", "created_at", "updated_at",
    },
}

INDEXES = {
    "users": {
        "uq_users_user_id": (["user_id"], True),
        "uq_users_email": (["email"], True),
        "ix_users_status": (["status"], False),
    },
    "organizations": {
        "uq_organizations_organization_id": (["organization_id"], True),
        "uq_organizations_slug": (["slug"], True),
        "ix_organizations_status": (["status"], False),
    },
    "organization_members": {
        "uq_organization_members_member_id": (["member_id"], True),
        "uq_organization_members_org_user": (["organization_id", "user_id"], True),
        "ix_organization_members_user_id": (["user_id"], False),
        "ix_organization_members_org_id": (["organization_id"], False),
        "ix_organization_members_role": (["role"], False),
        "ix_organization_members_status": (["status"], False),
    },
    "user_sessions": {
        "uq_user_sessions_session_id": (["session_id"], True),
        "uq_user_sessions_refresh_hash": (["refresh_token_hash"], True),
        "ix_user_sessions_user_id": (["user_id"], False),
        "ix_user_sessions_status": (["status"], False),
        "ix_user_sessions_expires_at": (["expires_at"], False),
        "ix_user_sessions_user_status": (["user_id", "status"], False),
    },
}


def _column_names(inspector: sa.Inspector, table_name: str) -> set[str]:
    return {column["name"] for column in inspector.get_columns(table_name)}


def _validate_existing(inspector: sa.Inspector, table_name: str) -> None:
    missing = EXPECTED_COLUMNS[table_name] - _column_names(inspector, table_name)
    if missing:
        raise RuntimeError(
            f"Safety check failed: {table_name} exists but is missing required "
            f"columns: {', '.join(sorted(missing))}."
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

    if not inspector.has_table("users"):
        op.create_table(
            "users",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("user_id", sa.String(length=128), nullable=False),
            sa.Column("email", sa.String(length=320), nullable=False),
            sa.Column("password_hash", sa.String(length=512), nullable=False),
            sa.Column("full_name", sa.String(length=255), nullable=False),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="ACTIVE"),
            sa.Column("email_verified", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
            sa.Column("last_login_at", sa.DateTime(), nullable=True),
            sa.CheckConstraint("status IN ('ACTIVE', 'DISABLED')", name="ck_users_status"),
            sa.PrimaryKeyConstraint("id"),
        )
    else:
        _validate_existing(inspector, "users")

    _create_missing_indexes(connection, "users")

    inspector = sa.inspect(connection)
    if not inspector.has_table("organizations"):
        op.create_table(
            "organizations",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("organization_id", sa.String(length=128), nullable=False),
            sa.Column("name", sa.String(length=255), nullable=False),
            sa.Column("slug", sa.String(length=255), nullable=False),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="ACTIVE"),
            sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
            sa.CheckConstraint("status IN ('ACTIVE', 'DISABLED')", name="ck_organizations_status"),
            sa.PrimaryKeyConstraint("id"),
        )
    else:
        _validate_existing(inspector, "organizations")

    _create_missing_indexes(connection, "organizations")

    inspector = sa.inspect(connection)
    if not inspector.has_table("organization_members"):
        op.create_table(
            "organization_members",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("member_id", sa.String(length=128), nullable=False),
            sa.Column("organization_id", sa.String(length=128), nullable=False),
            sa.Column("user_id", sa.String(length=128), nullable=False),
            sa.Column("role", sa.String(length=32), nullable=False, server_default="MEMBER"),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="ACTIVE"),
            sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
            sa.CheckConstraint("role IN ('OWNER', 'ADMIN', 'MEMBER')", name="ck_organization_members_role"),
            sa.CheckConstraint("status IN ('ACTIVE', 'INVITED', 'DISABLED')", name="ck_organization_members_status"),
            sa.ForeignKeyConstraint(["organization_id"], ["organizations.organization_id"]),
            sa.ForeignKeyConstraint(["user_id"], ["users.user_id"]),
            sa.PrimaryKeyConstraint("id"),
        )
    else:
        _validate_existing(inspector, "organization_members")

    inspector = sa.inspect(connection)
    if not inspector.has_table("user_sessions"):
        op.create_table(
            "user_sessions",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("session_id", sa.String(length=128), nullable=False),
            sa.Column("user_id", sa.String(length=128), nullable=False),
            sa.Column("refresh_token_hash", sa.String(length=128), nullable=False),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="ACTIVE"),
            sa.Column("expires_at", sa.DateTime(), nullable=False),
            sa.Column("last_seen_at", sa.DateTime(), nullable=True),
            sa.Column("revoked_at", sa.DateTime(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
            sa.CheckConstraint("status IN ('ACTIVE', 'REVOKED', 'EXPIRED')", name="ck_user_sessions_status"),
            sa.ForeignKeyConstraint(["user_id"], ["users.user_id"]),
            sa.PrimaryKeyConstraint("id"),
        )
    else:
        _validate_existing(inspector, "user_sessions")

    for table_name in INDEXES:
        _create_missing_indexes(connection, table_name)


def downgrade() -> None:
    raise RuntimeError(
        "Destructive downgrade is disabled. Restore a verified backup instead."
    )

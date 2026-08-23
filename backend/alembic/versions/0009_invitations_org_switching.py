"""Add organization invitations and per-session organization context.

Revision ID: 0009_invitations_org_switching
Revises: 0008_tenant_scope_columns

Strictly additive migration. No existing commerce, OAuth or tenant-owned row is
modified. Existing sessions remain valid and fall back to the user's primary
active organization until a session context is explicitly stored.
"""

from alembic import op
import sqlalchemy as sa


revision = "0009_invitations_org_switching"
down_revision = "0008_tenant_scope_columns"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "organization_invitations",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("invitation_id", sa.String(length=128), nullable=False),
        sa.Column("organization_id", sa.String(length=128), nullable=False),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("role", sa.String(length=32), nullable=False, server_default="MEMBER"),
        sa.Column("token_hash", sa.String(length=128), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="PENDING"),
        sa.Column("invited_by_user_id", sa.String(length=128), nullable=False),
        sa.Column("accepted_by_user_id", sa.String(length=128), nullable=True),
        sa.Column("expires_at", sa.DateTime(), nullable=False),
        sa.Column("accepted_at", sa.DateTime(), nullable=True),
        sa.Column("revoked_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint(
            "role IN ('ADMIN', 'MEMBER')",
            name="ck_organization_invitations_role",
        ),
        sa.CheckConstraint(
            "status IN ('PENDING', 'ACCEPTED', 'REVOKED', 'EXPIRED')",
            name="ck_organization_invitations_status",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.organization_id"],
        ),
        sa.ForeignKeyConstraint(["invited_by_user_id"], ["users.user_id"]),
        sa.ForeignKeyConstraint(["accepted_by_user_id"], ["users.user_id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "uq_organization_invitations_invitation_id",
        "organization_invitations",
        ["invitation_id"],
        unique=True,
    )
    op.create_index(
        "uq_organization_invitations_token_hash",
        "organization_invitations",
        ["token_hash"],
        unique=True,
    )
    op.create_index(
        "ix_organization_invitations_org_email",
        "organization_invitations",
        ["organization_id", "email"],
        unique=False,
    )
    op.create_index(
        "ix_organization_invitations_status_expires",
        "organization_invitations",
        ["status", "expires_at"],
        unique=False,
    )

    op.create_table(
        "session_organization_contexts",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("session_id", sa.String(length=128), nullable=False),
        sa.Column("user_id", sa.String(length=128), nullable=False),
        sa.Column("organization_id", sa.String(length=128), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["session_id"], ["user_sessions.session_id"]),
        sa.ForeignKeyConstraint(["user_id"], ["users.user_id"]),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.organization_id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "uq_session_organization_contexts_session_id",
        "session_organization_contexts",
        ["session_id"],
        unique=True,
    )
    op.create_index(
        "ix_session_organization_contexts_user_org",
        "session_organization_contexts",
        ["user_id", "organization_id"],
        unique=False,
    )


def downgrade() -> None:
    raise RuntimeError(
        "Destructive downgrade is disabled. Restore a verified backup instead."
    )

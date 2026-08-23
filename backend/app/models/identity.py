from sqlalchemy import Boolean
from sqlalchemy import CheckConstraint
from sqlalchemy import Column
from sqlalchemy import DateTime
from sqlalchemy import ForeignKey
from sqlalchemy import Index
from sqlalchemy import Integer
from sqlalchemy import String
from sqlalchemy import UniqueConstraint
from sqlalchemy import func
from sqlalchemy import text

from app.database.connection import Base


class UserModel(Base):
    __tablename__ = "users"
    __table_args__ = (
        Index("uq_users_user_id", "user_id", unique=True),
        Index("uq_users_email", "email", unique=True),
        Index("ix_users_status", "status"),
        CheckConstraint("status IN ('ACTIVE', 'DISABLED')", name="ck_users_status"),
    )

    id = Column(Integer, primary_key=True)
    user_id = Column(String(128), nullable=False)
    email = Column(String(320), nullable=False)
    password_hash = Column(String(512), nullable=False)
    full_name = Column(String(255), nullable=False)
    status = Column(String(32), nullable=False, default="ACTIVE", server_default="ACTIVE")
    email_verified = Column(Boolean, nullable=False, default=False, server_default=text("false"))
    created_at = Column(DateTime, nullable=False, server_default=func.now())
    updated_at = Column(DateTime, nullable=False, server_default=func.now())
    last_login_at = Column(DateTime)


class OrganizationModel(Base):
    __tablename__ = "organizations"
    __table_args__ = (
        Index("uq_organizations_organization_id", "organization_id", unique=True),
        Index("uq_organizations_slug", "slug", unique=True),
        Index("ix_organizations_status", "status"),
        CheckConstraint("status IN ('ACTIVE', 'DISABLED')", name="ck_organizations_status"),
    )

    id = Column(Integer, primary_key=True)
    organization_id = Column(String(128), nullable=False)
    name = Column(String(255), nullable=False)
    slug = Column(String(255), nullable=False)
    status = Column(String(32), nullable=False, default="ACTIVE", server_default="ACTIVE")
    created_at = Column(DateTime, nullable=False, server_default=func.now())
    updated_at = Column(DateTime, nullable=False, server_default=func.now())


class OrganizationMemberModel(Base):
    __tablename__ = "organization_members"
    __table_args__ = (
        Index("uq_organization_members_member_id", "member_id", unique=True),
        UniqueConstraint("organization_id", "user_id", name="uq_organization_members_org_user"),
        Index("ix_organization_members_user_id", "user_id"),
        Index("ix_organization_members_org_id", "organization_id"),
        Index("ix_organization_members_role", "role"),
        Index("ix_organization_members_status", "status"),
        CheckConstraint("role IN ('OWNER', 'ADMIN', 'MEMBER')", name="ck_organization_members_role"),
        CheckConstraint(
            "status IN ('ACTIVE', 'INVITED', 'DISABLED')",
            name="ck_organization_members_status",
        ),
    )

    id = Column(Integer, primary_key=True)
    member_id = Column(String(128), nullable=False)
    organization_id = Column(
        String(128), ForeignKey("organizations.organization_id"), nullable=False
    )
    user_id = Column(String(128), ForeignKey("users.user_id"), nullable=False)
    role = Column(String(32), nullable=False, default="MEMBER", server_default="MEMBER")
    status = Column(String(32), nullable=False, default="ACTIVE", server_default="ACTIVE")
    created_at = Column(DateTime, nullable=False, server_default=func.now())
    updated_at = Column(DateTime, nullable=False, server_default=func.now())


class UserSessionModel(Base):
    __tablename__ = "user_sessions"
    __table_args__ = (
        Index("uq_user_sessions_session_id", "session_id", unique=True),
        Index("uq_user_sessions_refresh_hash", "refresh_token_hash", unique=True),
        Index("ix_user_sessions_user_id", "user_id"),
        Index("ix_user_sessions_status", "status"),
        Index("ix_user_sessions_expires_at", "expires_at"),
        Index("ix_user_sessions_user_status", "user_id", "status"),
        CheckConstraint(
            "status IN ('ACTIVE', 'REVOKED', 'EXPIRED')",
            name="ck_user_sessions_status",
        ),
    )

    id = Column(Integer, primary_key=True)
    session_id = Column(String(128), nullable=False)
    user_id = Column(String(128), ForeignKey("users.user_id"), nullable=False)
    refresh_token_hash = Column(String(128), nullable=False)
    status = Column(String(32), nullable=False, default="ACTIVE", server_default="ACTIVE")
    expires_at = Column(DateTime, nullable=False)
    last_seen_at = Column(DateTime)
    revoked_at = Column(DateTime)
    created_at = Column(DateTime, nullable=False, server_default=func.now())
    updated_at = Column(DateTime, nullable=False, server_default=func.now())


class OrganizationInvitationModel(Base):
    __tablename__ = "organization_invitations"
    __table_args__ = (
        Index("uq_organization_invitations_invitation_id", "invitation_id", unique=True),
        Index("uq_organization_invitations_token_hash", "token_hash", unique=True),
        Index("ix_organization_invitations_org_email", "organization_id", "email"),
        Index("ix_organization_invitations_status_expires", "status", "expires_at"),
        CheckConstraint("role IN ('ADMIN', 'MEMBER')", name="ck_organization_invitations_role"),
        CheckConstraint(
            "status IN ('PENDING', 'ACCEPTED', 'REVOKED', 'EXPIRED')",
            name="ck_organization_invitations_status",
        ),
    )

    id = Column(Integer, primary_key=True)
    invitation_id = Column(String(128), nullable=False)
    organization_id = Column(
        String(128), ForeignKey("organizations.organization_id"), nullable=False
    )
    email = Column(String(320), nullable=False)
    role = Column(String(32), nullable=False, default="MEMBER", server_default="MEMBER")
    token_hash = Column(String(128), nullable=False)
    status = Column(String(32), nullable=False, default="PENDING", server_default="PENDING")
    invited_by_user_id = Column(String(128), ForeignKey("users.user_id"), nullable=False)
    accepted_by_user_id = Column(String(128), ForeignKey("users.user_id"))
    expires_at = Column(DateTime, nullable=False)
    accepted_at = Column(DateTime)
    revoked_at = Column(DateTime)
    created_at = Column(DateTime, nullable=False, server_default=func.now())
    updated_at = Column(DateTime, nullable=False, server_default=func.now())


class SessionOrganizationContextModel(Base):
    __tablename__ = "session_organization_contexts"
    __table_args__ = (
        Index("uq_session_organization_contexts_session_id", "session_id", unique=True),
        Index("ix_session_organization_contexts_user_org", "user_id", "organization_id"),
    )

    id = Column(Integer, primary_key=True)
    session_id = Column(String(128), ForeignKey("user_sessions.session_id"), nullable=False)
    user_id = Column(String(128), ForeignKey("users.user_id"), nullable=False)
    organization_id = Column(
        String(128), ForeignKey("organizations.organization_id"), nullable=False
    )
    created_at = Column(DateTime, nullable=False, server_default=func.now())
    updated_at = Column(DateTime, nullable=False, server_default=func.now())

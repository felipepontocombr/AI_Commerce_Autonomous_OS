from datetime import datetime
import uuid

from sqlalchemy import inspect
from sqlalchemy.exc import IntegrityError

from app.database.connection import SessionLocal
from app.models.identity import OrganizationInvitationModel
from app.models.identity import OrganizationMemberModel
from app.models.identity import OrganizationModel
from app.models.identity import UserModel
from app.models.identity import SessionOrganizationContextModel
from app.models.identity import UserSessionModel


class IdentityConflictError(RuntimeError):
    pass


class IdentityRepository:
    REQUIRED_TABLES = {"users", "organizations", "organization_members", "user_sessions"}

    def __init__(self, session_factory=SessionLocal):
        self.session_factory = session_factory

    def schema_ready(self):
        db = self.session_factory()
        try:
            tables = set(inspect(db.get_bind()).get_table_names())
            return self.REQUIRED_TABLES.issubset(tables)
        finally:
            db.close()

    @staticmethod
    def _user(record):
        if record is None:
            return None
        return {
            "user_id": record.user_id,
            "email": record.email,
            "password_hash": record.password_hash,
            "full_name": record.full_name,
            "status": record.status,
            "email_verified": bool(record.email_verified),
            "created_at": record.created_at,
            "updated_at": record.updated_at,
            "last_login_at": record.last_login_at,
        }

    @staticmethod
    def _organization(record):
        if record is None:
            return None
        return {
            "organization_id": record.organization_id,
            "name": record.name,
            "slug": record.slug,
            "status": record.status,
            "created_at": record.created_at,
            "updated_at": record.updated_at,
        }

    @staticmethod
    def _member(record):
        if record is None:
            return None
        return {
            "member_id": record.member_id,
            "organization_id": record.organization_id,
            "user_id": record.user_id,
            "role": record.role,
            "status": record.status,
            "created_at": record.created_at,
            "updated_at": record.updated_at,
        }

    @staticmethod
    def _session(record):
        if record is None:
            return None
        return {
            "session_id": record.session_id,
            "user_id": record.user_id,
            "refresh_token_hash": record.refresh_token_hash,
            "status": record.status,
            "expires_at": record.expires_at,
            "last_seen_at": record.last_seen_at,
            "revoked_at": record.revoked_at,
            "created_at": record.created_at,
            "updated_at": record.updated_at,
        }

    def get_user_by_email(self, email):
        db = self.session_factory()
        try:
            record = db.query(UserModel).filter(UserModel.email == email).one_or_none()
            return self._user(record)
        finally:
            db.close()

    def get_user_by_id(self, user_id):
        db = self.session_factory()
        try:
            record = db.query(UserModel).filter(UserModel.user_id == user_id).one_or_none()
            return self._user(record)
        finally:
            db.close()

    def get_organization(self, organization_id):
        db = self.session_factory()
        try:
            record = (
                db.query(OrganizationModel)
                .filter(OrganizationModel.organization_id == organization_id)
                .one_or_none()
            )
            return self._organization(record)
        finally:
            db.close()

    def create_user_with_organization(
        self,
        *,
        email,
        password_hash,
        full_name,
        organization_name,
        organization_slug,
        now,
    ):
        db = self.session_factory()
        try:
            user = UserModel(
                user_id=f"usr_{uuid.uuid4().hex}",
                email=email,
                password_hash=password_hash,
                full_name=full_name,
                status="ACTIVE",
                email_verified=False,
                created_at=now,
                updated_at=now,
            )
            organization = OrganizationModel(
                organization_id=f"org_{uuid.uuid4().hex}",
                name=organization_name,
                slug=organization_slug,
                status="ACTIVE",
                created_at=now,
                updated_at=now,
            )
            db.add(user)
            db.add(organization)
            db.flush()
            member = OrganizationMemberModel(
                member_id=f"mem_{uuid.uuid4().hex}",
                organization_id=organization.organization_id,
                user_id=user.user_id,
                role="OWNER",
                status="ACTIVE",
                created_at=now,
                updated_at=now,
            )
            db.add(member)
            db.commit()
            db.refresh(user)
            db.refresh(organization)
            db.refresh(member)
            return {
                "user": self._user(user),
                "organization": self._organization(organization),
                "membership": self._member(member),
            }
        except IntegrityError as error:
            db.rollback()
            raise IdentityConflictError("Email ou organização já cadastrados.") from error
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def get_primary_membership(self, user_id):
        db = self.session_factory()
        try:
            member = (
                db.query(OrganizationMemberModel)
                .filter(
                    OrganizationMemberModel.user_id == user_id,
                    OrganizationMemberModel.status == "ACTIVE",
                )
                .order_by(OrganizationMemberModel.id.asc())
                .first()
            )
            if member is None:
                return None
            organization = (
                db.query(OrganizationModel)
                .filter(OrganizationModel.organization_id == member.organization_id)
                .one_or_none()
            )
            return {
                "membership": self._member(member),
                "organization": self._organization(organization),
            }
        finally:
            db.close()

    def list_members(self, organization_id):
        db = self.session_factory()
        try:
            rows = (
                db.query(OrganizationMemberModel, UserModel)
                .join(UserModel, UserModel.user_id == OrganizationMemberModel.user_id)
                .filter(OrganizationMemberModel.organization_id == organization_id)
                .order_by(OrganizationMemberModel.id.asc())
                .all()
            )
            return [
                {
                    "member_id": member.member_id,
                    "user_id": user.user_id,
                    "email": user.email,
                    "full_name": user.full_name,
                    "role": member.role,
                    "status": member.status,
                }
                for member, user in rows
            ]
        finally:
            db.close()


    def get_member(self, organization_id, member_id):
        db = self.session_factory()
        try:
            record = (
                db.query(OrganizationMemberModel)
                .filter(
                    OrganizationMemberModel.organization_id == organization_id,
                    OrganizationMemberModel.member_id == member_id,
                )
                .one_or_none()
            )
            return self._member(record)
        finally:
            db.close()

    def count_active_owners(self, organization_id):
        db = self.session_factory()
        try:
            return int(
                db.query(OrganizationMemberModel)
                .filter(
                    OrganizationMemberModel.organization_id == organization_id,
                    OrganizationMemberModel.role == "OWNER",
                    OrganizationMemberModel.status == "ACTIVE",
                )
                .count()
            )
        finally:
            db.close()

    def update_member(self, organization_id, member_id, *, role=None, status=None, now=None):
        db = self.session_factory()
        try:
            record = (
                db.query(OrganizationMemberModel)
                .filter(
                    OrganizationMemberModel.organization_id == organization_id,
                    OrganizationMemberModel.member_id == member_id,
                )
                .one_or_none()
            )
            if record is None:
                return None
            if role is not None:
                record.role = role
            if status is not None:
                record.status = status
            if now is not None:
                record.updated_at = now
            db.commit()
            db.refresh(record)
            return self._member(record)
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def create_session(self, *, user_id, refresh_token_hash, expires_at, now):
        db = self.session_factory()
        try:
            record = UserSessionModel(
                session_id=f"ses_{uuid.uuid4().hex}",
                user_id=user_id,
                refresh_token_hash=refresh_token_hash,
                status="ACTIVE",
                expires_at=expires_at,
                last_seen_at=now,
                created_at=now,
                updated_at=now,
            )
            db.add(record)
            db.commit()
            db.refresh(record)
            return self._session(record)
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def get_session_by_id(self, session_id):
        db = self.session_factory()
        try:
            record = (
                db.query(UserSessionModel)
                .filter(UserSessionModel.session_id == session_id)
                .one_or_none()
            )
            return self._session(record)
        finally:
            db.close()

    def get_session_by_refresh_hash(self, refresh_token_hash):
        db = self.session_factory()
        try:
            record = (
                db.query(UserSessionModel)
                .filter(UserSessionModel.refresh_token_hash == refresh_token_hash)
                .one_or_none()
            )
            return self._session(record)
        finally:
            db.close()

    def rotate_session(self, *, session_id, refresh_token_hash, expires_at, now):
        db = self.session_factory()
        try:
            record = (
                db.query(UserSessionModel)
                .filter(UserSessionModel.session_id == session_id)
                .one_or_none()
            )
            if record is None:
                return None
            record.refresh_token_hash = refresh_token_hash
            record.expires_at = expires_at
            record.last_seen_at = now
            record.updated_at = now
            record.status = "ACTIVE"
            db.commit()
            db.refresh(record)
            return self._session(record)
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def revoke_session(self, session_id, now):
        db = self.session_factory()
        try:
            record = (
                db.query(UserSessionModel)
                .filter(UserSessionModel.session_id == session_id)
                .one_or_none()
            )
            if record is None:
                return False
            record.status = "REVOKED"
            record.revoked_at = now
            record.updated_at = now
            db.commit()
            return True
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()


    def collaboration_schema_ready(self):
        db = self.session_factory()
        try:
            tables = set(inspect(db.get_bind()).get_table_names())
            return {
                "organization_invitations",
                "session_organization_contexts",
            }.issubset(tables)
        finally:
            db.close()

    def get_membership(self, user_id, organization_id):
        db = self.session_factory()
        try:
            member = (
                db.query(OrganizationMemberModel)
                .filter(
                    OrganizationMemberModel.user_id == user_id,
                    OrganizationMemberModel.organization_id == organization_id,
                )
                .one_or_none()
            )
            if member is None:
                return None
            organization = (
                db.query(OrganizationModel)
                .filter(OrganizationModel.organization_id == organization_id)
                .one_or_none()
            )
            return {
                "membership": self._member(member),
                "organization": self._organization(organization),
            }
        finally:
            db.close()

    def list_user_memberships(self, user_id):
        db = self.session_factory()
        try:
            rows = (
                db.query(OrganizationMemberModel, OrganizationModel)
                .join(
                    OrganizationModel,
                    OrganizationModel.organization_id == OrganizationMemberModel.organization_id,
                )
                .filter(OrganizationMemberModel.user_id == user_id)
                .order_by(OrganizationMemberModel.id.asc())
                .all()
            )
            return [
                {
                    "membership": self._member(member),
                    "organization": self._organization(organization),
                }
                for member, organization in rows
            ]
        finally:
            db.close()

    @staticmethod
    def _invitation(record):
        if record is None:
            return None
        return {
            "invitation_id": record.invitation_id,
            "organization_id": record.organization_id,
            "email": record.email,
            "role": record.role,
            "token_hash": record.token_hash,
            "status": record.status,
            "invited_by_user_id": record.invited_by_user_id,
            "accepted_by_user_id": record.accepted_by_user_id,
            "expires_at": record.expires_at,
            "accepted_at": record.accepted_at,
            "revoked_at": record.revoked_at,
            "created_at": record.created_at,
            "updated_at": record.updated_at,
        }

    def create_invitation(
        self,
        *,
        organization_id,
        email,
        role,
        token_hash,
        invited_by_user_id,
        expires_at,
        now,
    ):
        db = self.session_factory()
        try:
            duplicate = (
                db.query(OrganizationInvitationModel)
                .filter(
                    OrganizationInvitationModel.organization_id == organization_id,
                    OrganizationInvitationModel.email == email,
                    OrganizationInvitationModel.status == "PENDING",
                    OrganizationInvitationModel.expires_at > now,
                )
                .first()
            )
            if duplicate is not None:
                raise IdentityConflictError("Já existe convite pendente para este email.")

            record = OrganizationInvitationModel(
                invitation_id=f"inv_{uuid.uuid4().hex}",
                organization_id=organization_id,
                email=email,
                role=role,
                token_hash=token_hash,
                status="PENDING",
                invited_by_user_id=invited_by_user_id,
                expires_at=expires_at,
                created_at=now,
                updated_at=now,
            )
            db.add(record)
            db.commit()
            db.refresh(record)
            return self._invitation(record)
        except IntegrityError as error:
            db.rollback()
            raise IdentityConflictError("Convite duplicado ou inválido.") from error
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def get_invitation_by_token_hash(self, token_hash):
        db = self.session_factory()
        try:
            record = (
                db.query(OrganizationInvitationModel)
                .filter(OrganizationInvitationModel.token_hash == token_hash)
                .one_or_none()
            )
            return self._invitation(record)
        finally:
            db.close()

    def list_invitations(self, organization_id):
        db = self.session_factory()
        try:
            rows = (
                db.query(OrganizationInvitationModel)
                .filter(OrganizationInvitationModel.organization_id == organization_id)
                .order_by(OrganizationInvitationModel.id.desc())
                .all()
            )
            return [self._invitation(row) for row in rows]
        finally:
            db.close()

    def revoke_invitation(self, organization_id, invitation_id, now):
        db = self.session_factory()
        try:
            record = (
                db.query(OrganizationInvitationModel)
                .filter(
                    OrganizationInvitationModel.organization_id == organization_id,
                    OrganizationInvitationModel.invitation_id == invitation_id,
                )
                .one_or_none()
            )
            if record is None:
                return None
            if record.status != "PENDING":
                return self._invitation(record)
            record.status = "REVOKED"
            record.revoked_at = now
            record.updated_at = now
            db.commit()
            db.refresh(record)
            return self._invitation(record)
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def expire_invitation(self, invitation_id, now):
        db = self.session_factory()
        try:
            record = (
                db.query(OrganizationInvitationModel)
                .filter(OrganizationInvitationModel.invitation_id == invitation_id)
                .one_or_none()
            )
            if record is None:
                return None
            if record.status == "PENDING":
                record.status = "EXPIRED"
                record.updated_at = now
                db.commit()
                db.refresh(record)
            return self._invitation(record)
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def accept_invitation_existing_user(self, *, invitation_id, user_id, now):
        db = self.session_factory()
        try:
            invitation = (
                db.query(OrganizationInvitationModel)
                .filter(OrganizationInvitationModel.invitation_id == invitation_id)
                .with_for_update()
                .one_or_none()
            )
            if invitation is None or invitation.status != "PENDING" or invitation.expires_at <= now:
                return None
            existing = (
                db.query(OrganizationMemberModel)
                .filter(
                    OrganizationMemberModel.organization_id == invitation.organization_id,
                    OrganizationMemberModel.user_id == user_id,
                )
                .one_or_none()
            )
            if existing is None:
                existing = OrganizationMemberModel(
                    member_id=f"mem_{uuid.uuid4().hex}",
                    organization_id=invitation.organization_id,
                    user_id=user_id,
                    role=invitation.role,
                    status="ACTIVE",
                    created_at=now,
                    updated_at=now,
                )
                db.add(existing)
            else:
                existing.role = invitation.role
                existing.status = "ACTIVE"
                existing.updated_at = now
            invitation.status = "ACCEPTED"
            invitation.accepted_by_user_id = user_id
            invitation.accepted_at = now
            invitation.updated_at = now
            db.commit()
            db.refresh(existing)
            db.refresh(invitation)
            return {
                "membership": self._member(existing),
                "invitation": self._invitation(invitation),
            }
        except IntegrityError as error:
            db.rollback()
            raise IdentityConflictError("Não foi possível aceitar o convite.") from error
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def accept_invitation_new_user(
        self,
        *,
        invitation_id,
        email,
        password_hash,
        full_name,
        now,
    ):
        db = self.session_factory()
        try:
            invitation = (
                db.query(OrganizationInvitationModel)
                .filter(OrganizationInvitationModel.invitation_id == invitation_id)
                .with_for_update()
                .one_or_none()
            )
            if invitation is None or invitation.status != "PENDING" or invitation.expires_at <= now:
                return None
            if invitation.email != email:
                return None
            if db.query(UserModel).filter(UserModel.email == email).first() is not None:
                raise IdentityConflictError(
                    "Email já possui usuário. Aceite o convite estando autenticado."
                )
            user = UserModel(
                user_id=f"usr_{uuid.uuid4().hex}",
                email=email,
                password_hash=password_hash,
                full_name=full_name,
                status="ACTIVE",
                email_verified=False,
                created_at=now,
                updated_at=now,
            )
            db.add(user)
            db.flush()
            member = OrganizationMemberModel(
                member_id=f"mem_{uuid.uuid4().hex}",
                organization_id=invitation.organization_id,
                user_id=user.user_id,
                role=invitation.role,
                status="ACTIVE",
                created_at=now,
                updated_at=now,
            )
            db.add(member)
            invitation.status = "ACCEPTED"
            invitation.accepted_by_user_id = user.user_id
            invitation.accepted_at = now
            invitation.updated_at = now
            db.commit()
            db.refresh(user)
            db.refresh(member)
            organization = (
                db.query(OrganizationModel)
                .filter(OrganizationModel.organization_id == invitation.organization_id)
                .one()
            )
            return {
                "user": self._user(user),
                "membership": self._member(member),
                "organization": self._organization(organization),
                "invitation": self._invitation(invitation),
            }
        except IntegrityError as error:
            db.rollback()
            raise IdentityConflictError("Não foi possível criar o usuário convidado.") from error
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def get_session_organization(self, session_id):
        if not self.collaboration_schema_ready():
            return None
        db = self.session_factory()
        try:
            record = (
                db.query(SessionOrganizationContextModel)
                .filter(SessionOrganizationContextModel.session_id == session_id)
                .one_or_none()
            )
            return record.organization_id if record is not None else None
        finally:
            db.close()

    def set_session_organization(self, *, session_id, user_id, organization_id, now):
        if not self.collaboration_schema_ready():
            return False
        db = self.session_factory()
        try:
            record = (
                db.query(SessionOrganizationContextModel)
                .filter(SessionOrganizationContextModel.session_id == session_id)
                .one_or_none()
            )
            if record is None:
                record = SessionOrganizationContextModel(
                    session_id=session_id,
                    user_id=user_id,
                    organization_id=organization_id,
                    created_at=now,
                    updated_at=now,
                )
                db.add(record)
            else:
                record.user_id = user_id
                record.organization_id = organization_id
                record.updated_at = now
            db.commit()
            return True
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def mark_login(self, user_id, now):
        db = self.session_factory()
        try:
            record = db.query(UserModel).filter(UserModel.user_id == user_id).one_or_none()
            if record is not None:
                record.last_login_at = now
                record.updated_at = now
                db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

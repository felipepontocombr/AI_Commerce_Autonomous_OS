from __future__ import annotations

from datetime import datetime
from datetime import timedelta
from datetime import timezone
import hashlib
import os
import re
import secrets
import unicodedata

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError
from argon2.exceptions import VerifyMismatchError
import jwt
from jwt.exceptions import InvalidTokenError

from app.repositories.identity_repository import IdentityConflictError
from app.repositories.identity_repository import IdentityRepository


class IdentityFeatureDisabled(RuntimeError):
    pass


class AuthConfigurationError(RuntimeError):
    pass


class IdentitySchemaUnavailable(RuntimeError):
    pass


class InvalidCredentialsError(RuntimeError):
    pass


class InvalidSessionError(RuntimeError):
    pass


class CollaborationSchemaUnavailable(RuntimeError):
    pass


class InvalidInvitationError(RuntimeError):
    pass


PASSWORD_HASHER = PasswordHasher()
JWT_ALGORITHM = "HS256"
JWT_ISSUER = "ai-commerce-autonomous-os"


def _utcnow_naive() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _bool_env(name: str, default: bool = False) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def identity_enabled() -> bool:
    return _bool_env("SAAS_IDENTITY_ENABLED", False)


def _jwt_secret() -> str:
    value = os.getenv("AI_COMMERCE_AUTH_JWT_SECRET", "")
    if len(value) < 32:
        raise AuthConfigurationError(
            "AI_COMMERCE_AUTH_JWT_SECRET deve possuir pelo menos 32 caracteres."
        )
    return value


def _access_minutes() -> int:
    return max(5, min(int(os.getenv("AI_COMMERCE_AUTH_ACCESS_MINUTES", "30")), 1440))


def _refresh_days() -> int:
    return max(1, min(int(os.getenv("AI_COMMERCE_AUTH_REFRESH_DAYS", "30")), 365))


def _invitation_hours() -> int:
    return max(1, min(int(os.getenv("SAAS_INVITATION_TTL_HOURS", "72")), 720))


def manual_invitation_delivery_enabled() -> bool:
    return _bool_env("SAAS_INVITATION_MANUAL_DELIVERY_ENABLED", False)


def normalize_email(value: str) -> str:
    return value.strip().lower()


def normalize_slug(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value)
    ascii_value = normalized.encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", ascii_value).strip("-").lower()
    return slug[:80] or f"workspace-{secrets.token_hex(4)}"


def hash_refresh_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def hash_password(password: str) -> str:
    if len(password) < 10:
        raise ValueError("A senha deve possuir pelo menos 10 caracteres.")
    return PASSWORD_HASHER.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return PASSWORD_HASHER.verify(password_hash, password)
    except (VerifyMismatchError, InvalidHashError):
        return False


class AuthService:
    def __init__(self, repository=None):
        self.repository = repository or IdentityRepository()

    def _require_enabled(self):
        if not identity_enabled():
            raise IdentityFeatureDisabled(
                "Fundação SaaS de identidade está desativada por feature flag."
            )
        _jwt_secret()
        if not self.repository.schema_ready():
            raise IdentitySchemaUnavailable(
                "Migration 0007_identity_tenancy ainda não está aplicada."
            )

    def _require_collaboration_schema(self):
        self._require_enabled()
        ready = getattr(self.repository, "collaboration_schema_ready", lambda: False)()
        if not ready:
            raise CollaborationSchemaUnavailable(
                "Migration 0009_invitations_org_switching ainda não está aplicada."
            )

    @staticmethod
    def _public_user(user):
        return {
            "user_id": user["user_id"],
            "email": user["email"],
            "full_name": user["full_name"],
            "status": user["status"],
            "email_verified": user["email_verified"],
        }

    @staticmethod
    def _public_organization(organization):
        return {
            "organization_id": organization["organization_id"],
            "name": organization["name"],
            "slug": organization["slug"],
            "status": organization["status"],
        }

    def _issue_tokens(self, user, membership, session_id=None):
        now = _utcnow_naive()
        refresh_token = secrets.token_urlsafe(48)
        refresh_hash = hash_refresh_token(refresh_token)
        refresh_expires = now + timedelta(days=_refresh_days())

        if session_id is None:
            session = self.repository.create_session(
                user_id=user["user_id"],
                refresh_token_hash=refresh_hash,
                expires_at=refresh_expires,
                now=now,
            )
        else:
            session = self.repository.rotate_session(
                session_id=session_id,
                refresh_token_hash=refresh_hash,
                expires_at=refresh_expires,
                now=now,
            )
            if session is None:
                raise InvalidSessionError("Sessão não encontrada.")

        access_seconds = _access_minutes() * 60
        issued_at = datetime.now(timezone.utc)
        payload = {
            "sub": user["user_id"],
            "sid": session["session_id"],
            "org": membership["organization_id"],
            "role": membership["role"],
            "type": "access",
            "iss": JWT_ISSUER,
            "iat": issued_at,
            "exp": issued_at + timedelta(seconds=access_seconds),
        }
        access_token = jwt.encode(payload, _jwt_secret(), algorithm=JWT_ALGORITHM)
        set_context = getattr(self.repository, "set_session_organization", None)
        if callable(set_context):
            set_context(
                session_id=session["session_id"],
                user_id=user["user_id"],
                organization_id=membership["organization_id"],
                now=now,
            )
        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "expires_in": access_seconds,
            "session_id": session["session_id"],
        }

    def register(self, *, email, password, full_name, organization_name):
        self._require_enabled()
        email = normalize_email(email)
        full_name = full_name.strip()
        organization_name = organization_name.strip()
        if not full_name or not organization_name:
            raise ValueError("Nome e organização são obrigatórios.")
        if self.repository.get_user_by_email(email) is not None:
            raise IdentityConflictError("Email já cadastrado.")

        password_hash = hash_password(password)
        slug = normalize_slug(organization_name)
        now = _utcnow_naive()
        created = self.repository.create_user_with_organization(
            email=email,
            password_hash=password_hash,
            full_name=full_name,
            organization_name=organization_name,
            organization_slug=f"{slug}-{secrets.token_hex(3)}",
            now=now,
        )
        membership = created["membership"]
        tokens = self._issue_tokens(created["user"], membership)
        return {
            **tokens,
            "user": self._public_user(created["user"]),
            "organization": self._public_organization(created["organization"]),
            "role": membership["role"],
        }

    def login(self, *, email, password):
        self._require_enabled()
        user = self.repository.get_user_by_email(normalize_email(email))
        if (
            user is None
            or user["status"] != "ACTIVE"
            or not verify_password(password, user["password_hash"])
        ):
            raise InvalidCredentialsError("Email ou senha inválidos.")

        tenancy = self.repository.get_primary_membership(user["user_id"])
        if (
            tenancy is None
            or tenancy["membership"]["status"] != "ACTIVE"
            or tenancy["organization"] is None
            or tenancy["organization"]["status"] != "ACTIVE"
        ):
            raise InvalidCredentialsError("Usuário sem organização ativa.")

        self.repository.mark_login(user["user_id"], _utcnow_naive())
        tokens = self._issue_tokens(user, tenancy["membership"])
        return {
            **tokens,
            "user": self._public_user(user),
            "organization": self._public_organization(tenancy["organization"]),
            "role": tenancy["membership"]["role"],
        }

    def refresh(self, refresh_token):
        self._require_enabled()
        now = _utcnow_naive()
        session = self.repository.get_session_by_refresh_hash(
            hash_refresh_token(refresh_token)
        )
        if (
            session is None
            or session["status"] != "ACTIVE"
            or session["expires_at"] <= now
        ):
            raise InvalidSessionError("Refresh token inválido ou expirado.")

        user = self.repository.get_user_by_id(session["user_id"])
        active_org = None
        get_session_org = getattr(self.repository, "get_session_organization", None)
        if callable(get_session_org):
            active_org = get_session_org(session["session_id"])
        if active_org:
            tenancy = self.repository.get_membership(session["user_id"], active_org)
        else:
            tenancy = self.repository.get_primary_membership(session["user_id"])
        if (
            user is None
            or user["status"] != "ACTIVE"
            or tenancy is None
            or tenancy["membership"]["status"] != "ACTIVE"
            or tenancy["organization"] is None
            or tenancy["organization"]["status"] != "ACTIVE"
        ):
            raise InvalidSessionError("Sessão sem identidade ativa.")

        tokens = self._issue_tokens(
            user,
            tenancy["membership"],
            session_id=session["session_id"],
        )
        return {
            **tokens,
            "user": self._public_user(user),
            "organization": self._public_organization(tenancy["organization"]),
            "role": tenancy["membership"]["role"],
        }

    def authenticate_access(self, access_token):
        self._require_enabled()
        try:
            payload = jwt.decode(
                access_token,
                _jwt_secret(),
                algorithms=[JWT_ALGORITHM],
                issuer=JWT_ISSUER,
                options={"require": ["exp", "iat", "iss", "sub", "sid", "org", "role", "type"]},
            )
        except InvalidTokenError as error:
            raise InvalidCredentialsError("Token de acesso inválido.") from error

        if payload.get("type") != "access":
            raise InvalidCredentialsError("Tipo de token inválido.")

        session = self.repository.get_session_by_id(payload["sid"])
        now = _utcnow_naive()
        if (
            session is None
            or session["status"] != "ACTIVE"
            or session["expires_at"] <= now
            or session["user_id"] != payload["sub"]
        ):
            raise InvalidSessionError("Sessão revogada ou expirada.")

        user = self.repository.get_user_by_id(payload["sub"])
        tenancy = self.repository.get_membership(payload["sub"], payload["org"])
        if (
            user is None
            or user["status"] != "ACTIVE"
            or tenancy is None
            or tenancy["membership"]["status"] != "ACTIVE"
            or tenancy["organization"] is None
            or tenancy["organization"]["status"] != "ACTIVE"
        ):
            raise InvalidCredentialsError("Contexto de organização inválido.")

        return {
            "user": self._public_user(user),
            "organization": self._public_organization(tenancy["organization"]),
            "role": tenancy["membership"]["role"],
            "session_id": session["session_id"],
        }

    def list_organizations(self, user_id):
        self._require_enabled()
        memberships = self.repository.list_user_memberships(user_id)
        return [
            {
                "organization": self._public_organization(item["organization"]),
                "role": item["membership"]["role"],
                "status": item["membership"]["status"],
            }
            for item in memberships
            if item["organization"] is not None
        ]

    def switch_organization(self, *, user_id, session_id, organization_id):
        self._require_collaboration_schema()
        user = self.repository.get_user_by_id(user_id)
        tenancy = self.repository.get_membership(user_id, organization_id)
        if (
            user is None
            or user["status"] != "ACTIVE"
            or tenancy is None
            or tenancy["membership"]["status"] != "ACTIVE"
            or tenancy["organization"] is None
            or tenancy["organization"]["status"] != "ACTIVE"
        ):
            raise InvalidCredentialsError("Organização não disponível para este usuário.")
        tokens = self._issue_tokens(user, tenancy["membership"], session_id=session_id)
        return {
            **tokens,
            "user": self._public_user(user),
            "organization": self._public_organization(tenancy["organization"]),
            "role": tenancy["membership"]["role"],
        }

    def create_invitation(
        self,
        *,
        organization_id,
        invited_by_user_id,
        actor_role,
        email,
        role,
    ):
        self._require_collaboration_schema()
        email = normalize_email(email)
        normalized_role = str(role or "MEMBER").strip().upper()
        if normalized_role not in {"ADMIN", "MEMBER"}:
            raise ValueError("Convites permitem apenas ADMIN ou MEMBER.")
        if str(actor_role).upper() != "OWNER" and normalized_role != "MEMBER":
            raise PermissionError("Somente OWNER pode convidar ADMIN.")

        existing_user = self.repository.get_user_by_email(email)
        if existing_user is not None:
            existing_membership = self.repository.get_membership(
                existing_user["user_id"], organization_id
            )
            if (
                existing_membership is not None
                and existing_membership["membership"]["status"] == "ACTIVE"
            ):
                raise IdentityConflictError("Usuário já pertence à organização.")

        raw_token = secrets.token_urlsafe(48)
        now = _utcnow_naive()
        invitation = self.repository.create_invitation(
            organization_id=organization_id,
            email=email,
            role=normalized_role,
            token_hash=hash_refresh_token(raw_token),
            invited_by_user_id=invited_by_user_id,
            expires_at=now + timedelta(hours=_invitation_hours()),
            now=now,
        )
        public = self._public_invitation(invitation, now=now)
        public["delivery"] = {
            "mode": "manual" if manual_invitation_delivery_enabled() else "not_configured",
            "token": raw_token if manual_invitation_delivery_enabled() else None,
        }
        return public

    @staticmethod
    def _public_invitation(invitation, *, now=None):
        current = now or _utcnow_naive()
        effective_status = invitation["status"]
        if effective_status == "PENDING" and invitation["expires_at"] <= current:
            effective_status = "EXPIRED"
        return {
            "invitation_id": invitation["invitation_id"],
            "organization_id": invitation["organization_id"],
            "email": invitation["email"],
            "role": invitation["role"],
            "status": effective_status,
            "expires_at": invitation["expires_at"],
            "created_at": invitation["created_at"],
        }

    def list_invitations(self, organization_id):
        self._require_collaboration_schema()
        now = _utcnow_naive()
        return [
            self._public_invitation(item, now=now)
            for item in self.repository.list_invitations(organization_id)
        ]

    def revoke_invitation(self, organization_id, invitation_id):
        self._require_collaboration_schema()
        invitation = self.repository.revoke_invitation(
            organization_id, invitation_id, _utcnow_naive()
        )
        if invitation is None:
            raise KeyError("Convite não encontrado.")
        return self._public_invitation(invitation)

    def preview_invitation(self, token):
        self._require_collaboration_schema()
        now = _utcnow_naive()
        invitation = self.repository.get_invitation_by_token_hash(hash_refresh_token(token))
        if invitation is None:
            raise InvalidInvitationError("Convite inválido.")
        if invitation["status"] == "PENDING" and invitation["expires_at"] <= now:
            self.repository.expire_invitation(invitation["invitation_id"], now)
            invitation["status"] = "EXPIRED"
        if invitation["status"] != "PENDING":
            raise InvalidInvitationError(
                f"Convite indisponível: {invitation['status']}."
            )
        organization = self.repository.get_organization(invitation["organization_id"])
        return {
            **self._public_invitation(invitation, now=now),
            "organization": self._public_organization(organization),
        }

    def accept_invitation_new_user(self, *, token, full_name, password):
        self._require_collaboration_schema()
        invitation = self.preview_invitation(token)
        password_hash = hash_password(password)
        now = _utcnow_naive()
        created = self.repository.accept_invitation_new_user(
            invitation_id=invitation["invitation_id"],
            email=invitation["email"],
            password_hash=password_hash,
            full_name=full_name.strip(),
            now=now,
        )
        if created is None:
            raise InvalidInvitationError("Convite não está mais disponível.")
        tokens = self._issue_tokens(created["user"], created["membership"])
        return {
            **tokens,
            "user": self._public_user(created["user"]),
            "organization": self._public_organization(created["organization"]),
            "role": created["membership"]["role"],
        }

    def accept_invitation_existing_user(self, *, token, user_id, session_id):
        self._require_collaboration_schema()
        invitation = self.preview_invitation(token)
        user = self.repository.get_user_by_id(user_id)
        if user is None or normalize_email(user["email"]) != normalize_email(invitation["email"]):
            raise InvalidInvitationError("Convite não pertence ao usuário autenticado.")
        accepted = self.repository.accept_invitation_existing_user(
            invitation_id=invitation["invitation_id"],
            user_id=user_id,
            now=_utcnow_naive(),
        )
        if accepted is None:
            raise InvalidInvitationError("Convite não está mais disponível.")
        organization = self.repository.get_organization(
            accepted["membership"]["organization_id"]
        )
        tokens = self._issue_tokens(
            user, accepted["membership"], session_id=session_id
        )
        return {
            **tokens,
            "user": self._public_user(user),
            "organization": self._public_organization(organization),
            "role": accepted["membership"]["role"],
        }

    def logout(self, session_id):
        self._require_enabled()
        self.repository.revoke_session(session_id, _utcnow_naive())
        return {"status": "logged_out"}

    def list_current_members(self, organization_id):
        self._require_enabled()
        return self.repository.list_members(organization_id)

    def update_current_member(
        self,
        *,
        organization_id,
        member_id,
        role=None,
        status=None,
    ):
        self._require_enabled()
        normalized_role = str(role).upper() if role is not None else None
        normalized_status = str(status).upper() if status is not None else None
        if normalized_role not in {None, "OWNER", "ADMIN", "MEMBER"}:
            raise ValueError("Role inválida.")
        if normalized_status not in {None, "ACTIVE", "DISABLED"}:
            raise ValueError("Status de membro inválido.")
        if normalized_role is None and normalized_status is None:
            raise ValueError("Informe role e/ou status para atualização.")

        current = self.repository.get_member(organization_id, member_id)
        if current is None:
            raise KeyError("Membro não encontrado.")

        removes_active_owner = (
            current["role"] == "OWNER"
            and current["status"] == "ACTIVE"
            and (
                (normalized_role is not None and normalized_role != "OWNER")
                or (normalized_status is not None and normalized_status != "ACTIVE")
            )
        )
        if removes_active_owner and self.repository.count_active_owners(organization_id) <= 1:
            raise ValueError("A organização precisa manter pelo menos um OWNER ativo.")

        updated = self.repository.update_member(
            organization_id,
            member_id,
            role=normalized_role,
            status=normalized_status,
            now=_utcnow_naive(),
        )
        if updated is None:
            raise KeyError("Membro não encontrado.")
        return updated


def identity_runtime_status():
    secret = os.getenv("AI_COMMERCE_AUTH_JWT_SECRET", "")
    return {
        "enabled": identity_enabled(),
        "jwt_configured": len(secret) >= 32,
        "migration_target": os.getenv(
            "AI_COMMERCE_MIGRATION_TARGET", "0006_marketplace_oauth"
        ),
        "required_migration": "0007_identity_tenancy",
        "collaboration_migration": "0009_invitations_org_switching",
        "manual_invitation_delivery": manual_invitation_delivery_enabled(),
    }

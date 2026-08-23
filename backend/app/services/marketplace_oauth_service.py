from __future__ import annotations

from datetime import datetime
from datetime import timedelta
from datetime import timezone
import hashlib
import json
import os
import secrets
from typing import Any
from urllib.parse import urlsplit
from uuid import uuid4

from app.connectors.oauth.base import OAuthAuthorizationCodeError
from app.connectors.oauth.base import OAuthIdentityMismatchError
from app.connectors.oauth.base import OAuthRefreshTokenError
from app.connectors.oauth.base import OAuthRefreshUncertainError
from app.connectors.oauth.base import OAuthTransport
from app.connectors.oauth.pkce import build_code_challenge
from app.connectors.oauth.pkce import generate_code_verifier
from app.connectors.oauth.pkce import generate_state
from app.repositories.marketplace_connector_repository import (
    MarketplaceConnectorRepository,
)
from app.repositories.marketplace_oauth_repository import (
    MarketplaceOAuthRepository,
)
from app.repositories.marketplace_oauth_repository import (
    MarketplaceOAuthSessionConflictError as RepositoryOAuthSessionConflictError,
)
from app.repositories.runtime_secret_repository import (
    RuntimeSecretNotFoundError,
)
from app.repositories.runtime_secret_repository import (
    RuntimeSecretVersionConflictError,
)
from app.services.runtime_secret_service import RuntimeSecretDeletedError
from app.services.runtime_secret_service import RuntimeSecretStore


MERCADO_LIVRE = "mercado_livre"
OAUTH_ENABLED_ENV = "MERCADO_LIVRE_OAUTH_ENABLED"
OAUTH_TRANSPORT_ENV = "MERCADO_LIVRE_OAUTH_TRANSPORT"
OAUTH_REDIRECT_URIS_ENV = "MERCADO_LIVRE_OAUTH_REDIRECT_URIS_JSON"


def utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def parse_datetime(value: str | datetime | None) -> datetime | None:
    if value is None or isinstance(value, datetime):
        return value
    return datetime.fromisoformat(str(value).replace("Z", "+00:00")).replace(
        tzinfo=None
    )


class MarketplaceOAuthError(RuntimeError):
    code = "MARKETPLACE_OAUTH_ERROR"
    status_code = 400


class MarketplaceOAuthConfigurationError(MarketplaceOAuthError):
    code = "OAUTH_NOT_CONFIGURED"
    status_code = 503


class MarketplaceOAuthValidationError(MarketplaceOAuthError):
    code = "OAUTH_VALIDATION_ERROR"


class MarketplaceOAuthSessionNotFoundError(MarketplaceOAuthError):
    code = "OAUTH_SESSION_NOT_FOUND"
    status_code = 404


class MarketplaceOAuthSessionConflictError(MarketplaceOAuthError):
    code = "OAUTH_SESSION_CONFLICT"
    status_code = 409


class MarketplaceOAuthSessionExpiredError(MarketplaceOAuthError):
    code = "OAUTH_SESSION_EXPIRED"
    status_code = 410


class MarketplaceOAuthAccountNotFoundError(MarketplaceOAuthError):
    code = "OAUTH_ACCOUNT_NOT_FOUND"
    status_code = 404


class MarketplaceOAuthVersionConflictError(MarketplaceOAuthError):
    code = "OAUTH_TOKEN_VERSION_CONFLICT"
    status_code = 409


class MarketplaceOAuthReauthRequiredError(MarketplaceOAuthError):
    code = "OAUTH_REAUTH_REQUIRED"
    status_code = 409


class MarketplaceOAuthRefreshUncertainError(MarketplaceOAuthError):
    code = "OAUTH_REFRESH_UNCERTAIN"
    status_code = 503


class MarketplaceOAuthService:
    def __init__(
        self,
        *,
        oauth_repository: MarketplaceOAuthRepository,
        account_repository: MarketplaceConnectorRepository,
        secret_store: RuntimeSecretStore,
        transport: OAuthTransport,
        allowed_redirect_uris: set[str] | list[str] | tuple[str, ...],
        session_ttl_seconds: int = 600,
        now_factory=utc_now,
    ):
        normalized_redirects = {
            self._normalize_redirect_uri(value)
            for value in allowed_redirect_uris
        }
        if not normalized_redirects:
            raise MarketplaceOAuthConfigurationError(
                "Nenhum redirect URI OAuth foi autorizado"
            )
        if int(session_ttl_seconds) < 60 or int(session_ttl_seconds) > 3600:
            raise MarketplaceOAuthConfigurationError(
                "TTL da sessão OAuth deve ficar entre 60 e 3600 segundos"
            )
        self.oauth_repository = oauth_repository
        self.account_repository = account_repository
        self.secret_store = secret_store
        self.transport = transport
        self.allowed_redirect_uris = normalized_redirects
        self.session_ttl_seconds = int(session_ttl_seconds)
        self.now_factory = now_factory

    @staticmethod
    def redirect_uris_from_environment() -> set[str]:
        raw = os.getenv(OAUTH_REDIRECT_URIS_ENV, "[]").strip() or "[]"
        try:
            values = json.loads(raw)
        except json.JSONDecodeError as exc:
            error = MarketplaceOAuthConfigurationError(
                f"{OAUTH_REDIRECT_URIS_ENV} não contém JSON válido"
            )
            error.__cause__ = exc
            raise error
        if not isinstance(values, list):
            raise MarketplaceOAuthConfigurationError(
                f"{OAUTH_REDIRECT_URIS_ENV} deve ser uma lista JSON"
            )
        return {str(value) for value in values}

    def start_authorization(
        self,
        *,
        redirect_uri: str,
        display_name: str | None = None,
        account_id: str | None = None,
    ) -> dict[str, Any]:
        redirect = self._require_allowed_redirect(redirect_uri)
        account = None
        if account_id:
            account = self._get_account(account_id)
            self._validate_marketplace_account(account)

        oauth_session_id = f"mos_{uuid4().hex}"
        state = generate_state()
        code_verifier = generate_code_verifier()
        code_challenge = build_code_challenge(code_verifier)
        pkce_secret_reference = (
            "secret://oauth/mercado_livre/sessions/"
            f"{oauth_session_id}"
        )
        expires_at = self.now_factory() + timedelta(
            seconds=self.session_ttl_seconds
        )
        context = {
            "code_verifier": code_verifier,
            "redirect_uri": redirect,
            "account_id": account_id,
            "display_name": (
                str(display_name).strip()
                if display_name
                else (
                    account["display_name"] if account else "Mercado Livre"
                )
            ),
            "created_for": "AUTHORIZE",
        }

        self.secret_store.create_json(pkce_secret_reference, context)
        try:
            session = self.oauth_repository.create_session(
                {
                    "oauth_session_id": oauth_session_id,
                    "marketplace": MERCADO_LIVRE,
                    "state_hash": self._hash_value(state),
                    "pkce_secret_reference": pkce_secret_reference,
                    "redirect_uri_hash": self._hash_value(redirect),
                    "status": "PENDING",
                    "expires_at": expires_at,
                }
            )
        except Exception:
            self._delete_secret_if_active(pkce_secret_reference)
            raise

        authorization_url = self.transport.build_authorization_url(
            state=state,
            code_challenge=code_challenge,
            redirect_uri=redirect,
        )
        return {
            "oauth_session_id": oauth_session_id,
            "marketplace": MERCADO_LIVRE,
            "authorization_url": authorization_url,
            "state": state,
            "code_challenge": code_challenge,
            "code_challenge_method": "S256",
            "expires_at": session["expires_at"],
            "status": session["status"],
        }

    def complete_callback(
        self,
        *,
        code: str,
        state: str,
        redirect_uri: str,
    ) -> dict[str, Any]:
        if not str(code or "").strip() or not str(state or "").strip():
            raise MarketplaceOAuthValidationError(
                "Code e state são obrigatórios"
            )
        redirect = self._require_allowed_redirect(redirect_uri)
        state_hash = self._hash_value(str(state))
        session = self.oauth_repository.get_by_state_hash(state_hash)
        if session is None:
            raise MarketplaceOAuthSessionNotFoundError(
                "Sessão OAuth não encontrada"
            )
        self._validate_pending_session(session)
        if session["redirect_uri_hash"] != self._hash_value(redirect):
            raise MarketplaceOAuthValidationError(
                "Redirect URI não corresponde à sessão OAuth"
            )

        context_reference = session["pkce_secret_reference"]
        token_reference = None
        token_metadata = None
        old_token_reference = None
        try:
            context = self.secret_store.resolve_json(context_reference)
            if context.get("redirect_uri") != redirect:
                raise MarketplaceOAuthValidationError(
                    "Contexto OAuth não corresponde ao redirect URI"
                )
            token_bundle = self.transport.exchange_code(
                code=str(code),
                code_verifier=str(context.get("code_verifier") or ""),
                redirect_uri=redirect,
            )
            normalized_bundle = self._normalize_token_bundle(token_bundle)
            identity = self.transport.fetch_identity(
                normalized_bundle["access_token"]
            )
            normalized_identity = self._normalize_identity(identity)
            if str(normalized_bundle["user_id"]) != str(
                normalized_identity["user_id"]
            ):
                raise OAuthIdentityMismatchError(
                    "Identidade OAuth divergente"
                )

            account = None
            context_account_id = context.get("account_id")
            if context_account_id:
                account = self._get_account(str(context_account_id))
                self._validate_marketplace_account(account)
                external = account.get("external_account_id")
                if external and str(external) != str(
                    normalized_identity["user_id"]
                ):
                    raise OAuthIdentityMismatchError(
                        "Identidade OAuth não pertence à conta informada"
                    )
            if account is None:
                account = self.account_repository.get_account_by_external(
                    marketplace=MERCADO_LIVRE,
                    external_account_id=str(normalized_identity["user_id"]),
                    connector_type="api",
                )

            account_id = account["account_id"] if account else f"mca_{uuid4().hex}"
            token_reference = (
                "secret://marketplace/mercado_livre/accounts/"
                f"{account_id}/oauth-token/{uuid4().hex}"
            )
            token_metadata = self.secret_store.create_json(
                token_reference,
                normalized_bundle,
            )
            safe_settings = self._oauth_settings(
                existing=account.get("settings") if account else None,
                token_bundle=normalized_bundle,
                token_version=int(token_metadata["version"]),
                connection_status="CONNECTED_DISABLED",
            )
            account_changes = {
                "external_account_id": str(normalized_identity["user_id"]),
                "connector_type": "api",
                "credential_reference": token_reference,
                "settings": safe_settings,
                "status": "DISABLED",
                "sync_enabled": False,
                "next_sync_at": None,
                "last_error_code": None,
                "last_error_at": None,
            }
            if account:
                old_token_reference = account.get("credential_reference")
                updated_account = self.account_repository.update_account(
                    account_id,
                    {
                        **account_changes,
                        "display_name": self._display_name(
                            context.get("display_name"),
                            normalized_identity,
                        ),
                    },
                )
                if updated_account is None:
                    raise MarketplaceOAuthAccountNotFoundError(
                        "Conta OAuth não encontrada"
                    )
                account = updated_account
            else:
                account = self.account_repository.create_account(
                    {
                        "account_id": account_id,
                        "marketplace": MERCADO_LIVRE,
                        "display_name": self._display_name(
                            context.get("display_name"),
                            normalized_identity,
                        ),
                        **account_changes,
                        "sync_interval_minutes": 60,
                        "rate_limit_requests": 60,
                        "rate_limit_window_seconds": 60,
                    }
                )

            self.oauth_repository.mark_used(session["oauth_session_id"])
            self._delete_secret_if_active(context_reference)
            if old_token_reference and old_token_reference != token_reference:
                self._delete_secret_if_active(old_token_reference)
            return self._safe_status(account, token_metadata)
        except (
            OAuthAuthorizationCodeError,
            OAuthIdentityMismatchError,
            MarketplaceOAuthValidationError,
        ) as exc:
            print(
                "OAUTH CALLBACK DEBUG:",
                type(exc).__name__,
                str(exc),
            )
            self._fail_session(
                session,
                getattr(exc, "code", "OAUTH_CALLBACK_FAILED"),
            )
            if token_reference and token_metadata:
                self._delete_secret_if_active(token_reference)
            raise MarketplaceOAuthValidationError(
                "Callback OAuth rejeitado"
            ) from exc
        except Exception:
            if token_reference and token_metadata:
                self._delete_secret_if_active(token_reference)
            raise

    def status(self, account_id: str) -> dict[str, Any]:
        account = self._get_account(account_id)
        self._validate_marketplace_account(account)
        reference = account.get("credential_reference")
        metadata = None
        if reference:
            try:
                metadata = self.secret_store.metadata(
                    reference,
                    include_deleted=True,
                )
            except RuntimeSecretNotFoundError:
                metadata = None
        return self._safe_status(account, metadata)

    def refresh(
        self,
        account_id: str,
        *,
        expected_version: int,
    ) -> dict[str, Any]:
        account = self._get_account(account_id)
        self._validate_marketplace_account(account)
        reference = str(account.get("credential_reference") or "")
        if not reference:
            raise MarketplaceOAuthReauthRequiredError(
                "A conta precisa ser autorizada novamente"
            )
        try:
            metadata = self.secret_store.metadata(reference)
            if int(metadata["version"]) != int(expected_version):
                raise MarketplaceOAuthVersionConflictError(
                    "A versão do token mudou antes do refresh"
                )
            current_bundle = self.secret_store.resolve_json(reference)
            new_bundle = self.transport.refresh_token(
                str(current_bundle.get("refresh_token") or "")
            )
            normalized_bundle = self._normalize_token_bundle(new_bundle)
            identity = self._normalize_identity(
                self.transport.fetch_identity(normalized_bundle["access_token"])
            )
            if str(identity["user_id"]) != str(account["external_account_id"]):
                raise OAuthIdentityMismatchError(
                    "Identidade OAuth divergente no refresh"
                )
            rotated = self.secret_store.rotate_json(
                reference,
                normalized_bundle,
                expected_version=int(expected_version),
            )
            updated = self.account_repository.update_account(
                account_id,
                {
                    "settings": self._oauth_settings(
                        existing=account.get("settings"),
                        token_bundle=normalized_bundle,
                        token_version=int(rotated["version"]),
                        connection_status="CONNECTED_DISABLED",
                    ),
                    "status": "DISABLED",
                    "sync_enabled": False,
                    "next_sync_at": None,
                    "last_error_code": None,
                    "last_error_at": None,
                },
            )
            return self._safe_status(updated or account, rotated)
        except RuntimeSecretVersionConflictError as exc:
            raise MarketplaceOAuthVersionConflictError(
                "A versão do token mudou antes do refresh"
            ) from exc
        except (RuntimeSecretDeletedError, RuntimeSecretNotFoundError) as exc:
            self._mark_reauth(account_id, "OAUTH_REAUTH_REQUIRED")
            raise MarketplaceOAuthReauthRequiredError(
                "A conta precisa ser autorizada novamente"
            ) from exc
        except OAuthRefreshTokenError as exc:
            self._mark_reauth(account_id, "OAUTH_REAUTH_REQUIRED")
            raise MarketplaceOAuthReauthRequiredError(
                "A conta precisa ser autorizada novamente"
            ) from exc
        except OAuthRefreshUncertainError as exc:
            self._mark_reauth(account_id, "OAUTH_REFRESH_UNCERTAIN")
            raise MarketplaceOAuthRefreshUncertainError(
                "Resultado do refresh é incerto; nova autorização é necessária"
            ) from exc
        except OAuthIdentityMismatchError as exc:
            self._mark_reauth(account_id, "OAUTH_IDENTITY_MISMATCH")
            raise MarketplaceOAuthReauthRequiredError(
                "A identidade OAuth precisa ser confirmada novamente"
            ) from exc

    def disconnect(
        self,
        account_id: str,
        *,
        expected_version: int,
    ) -> dict[str, Any]:
        account = self._get_account(account_id)
        self._validate_marketplace_account(account)
        reference = str(account.get("credential_reference") or "")
        metadata = None
        if reference:
            try:
                metadata = self.secret_store.metadata(
                    reference,
                    include_deleted=True,
                )
                if metadata["status"] == "ACTIVE":
                    if int(metadata["version"]) != int(expected_version):
                        raise MarketplaceOAuthVersionConflictError(
                            "A versão do token mudou antes da desconexão"
                        )
                    bundle = self.secret_store.resolve_json(reference)
                    self.transport.revoke_token(
                        str(bundle.get("access_token") or "")
                    )
                    metadata = self.secret_store.delete(
                        reference,
                        expected_version=int(expected_version),
                    )
            except RuntimeSecretVersionConflictError as exc:
                raise MarketplaceOAuthVersionConflictError(
                    "A versão do token mudou antes da desconexão"
                ) from exc
            except RuntimeSecretNotFoundError:
                metadata = None

        settings = dict(account.get("settings") or {})
        settings.update(
            {
                "oauth_connection_status": "DISCONNECTED",
                "oauth_disconnected_at": self.now_factory().isoformat(),
            }
        )
        updated = self.account_repository.update_account(
            account_id,
            {
                "settings": settings,
                "status": "DISABLED",
                "sync_enabled": False,
                "next_sync_at": None,
                "last_error_code": "OAUTH_DISCONNECTED",
                "last_error_at": self.now_factory(),
            },
        )
        return self._safe_status(updated or account, metadata)

    def cancel_session(self, oauth_session_id: str) -> dict[str, Any]:
        session = self.oauth_repository.get_session(oauth_session_id)
        if session is None:
            raise MarketplaceOAuthSessionNotFoundError(
                "Sessão OAuth não encontrada"
            )
        if session["status"] != "PENDING":
            raise MarketplaceOAuthSessionConflictError(
                "Sessão OAuth não pode mais ser cancelada"
            )
        try:
            cancelled = self.oauth_repository.cancel(oauth_session_id)
        except RepositoryOAuthSessionConflictError as exc:
            raise MarketplaceOAuthSessionConflictError(
                "Sessão OAuth não pode mais ser cancelada"
            ) from exc
        self._delete_secret_if_active(session["pkce_secret_reference"])
        return self.oauth_repository.public_session(cancelled)

    def _validate_pending_session(self, session: dict[str, Any]) -> None:
        status = session["status"]
        if status != "PENDING":
            raise MarketplaceOAuthSessionConflictError(
                "Sessão OAuth já foi finalizada"
            )
        expires_at = parse_datetime(session["expires_at"])
        if expires_at is None or expires_at <= self.now_factory():
            try:
                self.oauth_repository.mark_expired(session["oauth_session_id"])
            finally:
                self._delete_secret_if_active(
                    session["pkce_secret_reference"]
                )
            raise MarketplaceOAuthSessionExpiredError(
                "Sessão OAuth expirada"
            )

    def _fail_session(self, session: dict[str, Any], error_code: str) -> None:
        try:
            self.oauth_repository.mark_failed(
                session["oauth_session_id"],
                error_code,
            )
        except RepositoryOAuthSessionConflictError:
            pass
        self._delete_secret_if_active(session["pkce_secret_reference"])

    def _mark_reauth(self, account_id: str, error_code: str) -> None:
        self.account_repository.update_account(
            account_id,
            {
                "status": "ERROR",
                "sync_enabled": False,
                "next_sync_at": None,
                "last_error_code": error_code,
                "last_error_at": self.now_factory(),
            },
        )

    def _delete_secret_if_active(self, reference: str | None) -> None:
        if not reference:
            return
        try:
            metadata = self.secret_store.metadata(
                reference,
                include_deleted=True,
            )
            if metadata["status"] == "ACTIVE":
                self.secret_store.delete(
                    reference,
                    expected_version=int(metadata["version"]),
                )
        except (RuntimeSecretNotFoundError, RuntimeSecretDeletedError):
            return

    def _get_account(self, account_id: str) -> dict[str, Any]:
        account = self.account_repository.get_account(account_id)
        if account is None:
            raise MarketplaceOAuthAccountNotFoundError(
                "Conta OAuth não encontrada"
            )
        return account

    @staticmethod
    def _validate_marketplace_account(account: dict[str, Any]) -> None:
        if account["marketplace"] != MERCADO_LIVRE:
            raise MarketplaceOAuthValidationError(
                "A conta não pertence ao Mercado Livre"
            )
        if account["connector_type"] != "api":
            raise MarketplaceOAuthValidationError(
                "A conta não é um conector API"
            )

    def _safe_status(
        self,
        account: dict[str, Any],
        token_metadata: dict[str, Any] | None,
    ) -> dict[str, Any]:
        settings = account.get("settings") or {}
        token_status = token_metadata.get("status") if token_metadata else None
        error_code = account.get("last_error_code")
        if error_code == "OAUTH_REAUTH_REQUIRED":
            oauth_status = "REAUTH_REQUIRED"
        elif error_code in {"OAUTH_REFRESH_UNCERTAIN", "OAUTH_IDENTITY_MISMATCH"}:
            oauth_status = "ERROR"
        elif token_status == "ACTIVE":
            oauth_status = "CONNECTED_DISABLED"
        elif token_status == "DELETED" or error_code == "OAUTH_DISCONNECTED":
            oauth_status = "DISCONNECTED"
        else:
            oauth_status = "NOT_CONNECTED"
        return {
            "account_id": account["account_id"],
            "marketplace": account["marketplace"],
            "external_account_id": account.get("external_account_id"),
            "display_name": account["display_name"],
            "connector_type": account["connector_type"],
            "account_status": account["status"],
            "sync_enabled": bool(account["sync_enabled"]),
            "next_sync_at": account.get("next_sync_at"),
            "oauth_status": oauth_status,
            "token_status": token_status,
            "token_version": (
                int(token_metadata["version"]) if token_metadata else None
            ),
            "token_expires_at": settings.get("oauth_expires_at"),
            "scopes": settings.get("oauth_scopes") or [],
            "requires_reauthorization": oauth_status in {
            "REAUTH_REQUIRED",
            "ERROR",
            "DISCONNECTED",
            },
            "error_code": error_code,
        }

    def _oauth_settings(
        self,
        *,
        existing: dict[str, Any] | None,
        token_bundle: dict[str, Any],
        token_version: int,
        connection_status: str,
    ) -> dict[str, Any]:
        settings = dict(existing or {})
        scope = token_bundle.get("scope") or ""
        scopes = (
            [item for item in str(scope).split() if item]
            if not isinstance(scope, list)
            else [str(item) for item in scope]
        )
        settings.update(
            {
                "oauth_connection_status": connection_status,
                "oauth_token_version": int(token_version),
                "oauth_expires_at": token_bundle["expires_at"],
                "oauth_scopes": scopes,
                "oauth_updated_at": self.now_factory().isoformat(),
            }
        )
        return settings

    def _normalize_token_bundle(
        self,
        bundle: dict[str, Any],
    ) -> dict[str, Any]:
        if not isinstance(bundle, dict):
            raise MarketplaceOAuthValidationError(
                "Resposta OAuth simulada inválida"
            )
        access_token = str(bundle.get("access_token") or "")
        refresh_token = str(bundle.get("refresh_token") or "")
        user_id = bundle.get("user_id")
        if not access_token or not refresh_token or user_id in {None, ""}:
            raise MarketplaceOAuthValidationError(
                "Resposta OAuth simulada incompleta"
            )
        expires_in = int(bundle.get("expires_in") or 0)
        if expires_in < 60 or expires_in > 2592000:
            raise MarketplaceOAuthValidationError(
                "Validade do token OAuth simulada é inválida"
            )
        obtained_at = self.now_factory()
        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": str(bundle.get("token_type") or "Bearer"),
            "expires_in": expires_in,
            "scope": bundle.get("scope") or "",
            "user_id": str(user_id),
            "obtained_at": obtained_at.isoformat(),
            "expires_at": (obtained_at + timedelta(seconds=expires_in)).isoformat(),
        }

    @staticmethod
    def _normalize_identity(identity: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(identity, dict) or identity.get("user_id") in {None, ""}:
            raise OAuthIdentityMismatchError(
                "Não foi possível confirmar a identidade OAuth"
            )
        return {
            "user_id": str(identity["user_id"]),
            "nickname": str(identity.get("nickname") or "").strip(),
            "site_id": str(identity.get("site_id") or "").strip(),
        }

    @staticmethod
    def _display_name(
        requested: str | None,
        identity: dict[str, Any],
    ) -> str:
        value = str(requested or "").strip() or identity.get("nickname") or "Mercado Livre"
        return str(value)[:256]

    def _require_allowed_redirect(self, redirect_uri: str) -> str:
        normalized = self._normalize_redirect_uri(redirect_uri)
        if normalized not in self.allowed_redirect_uris:
            raise MarketplaceOAuthValidationError(
                "Redirect URI não autorizado"
            )
        return normalized

    @staticmethod
    def _normalize_redirect_uri(redirect_uri: str) -> str:
        value = str(redirect_uri or "").strip()
        parsed = urlsplit(value)
        if (
            parsed.scheme not in {"http", "https"}
            or not parsed.netloc
            or parsed.fragment
            or parsed.username
            or parsed.password
        ):
            raise MarketplaceOAuthValidationError(
                "Redirect URI inválido"
            )
        return value

    @staticmethod
    def _hash_value(value: str) -> str:
        return hashlib.sha256(str(value).encode("utf-8")).hexdigest()

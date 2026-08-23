from __future__ import annotations

from datetime import datetime
from datetime import timezone
from typing import Any

from sqlalchemy.exc import IntegrityError

from app.database.connection import SessionLocal
from app.models.marketplace_live_connector import MarketplaceOAuthSessionModel


def utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class MarketplaceOAuthRepositoryError(RuntimeError):
    code = "MARKETPLACE_OAUTH_REPOSITORY_ERROR"


class MarketplaceOAuthSessionConflictError(MarketplaceOAuthRepositoryError):
    code = "OAUTH_SESSION_CONFLICT"


class MarketplaceOAuthSessionNotFoundError(MarketplaceOAuthRepositoryError):
    code = "OAUTH_SESSION_NOT_FOUND"


class MarketplaceOAuthRepository:
    def __init__(self, session_factory=SessionLocal):
        self.session_factory = session_factory

    def create_session(self, data: dict[str, Any]) -> dict[str, Any]:
        db = self.session_factory()
        now = utc_now()
        try:
            record = MarketplaceOAuthSessionModel(
                oauth_session_id=data["oauth_session_id"],
                marketplace=data["marketplace"],
                state_hash=data["state_hash"],
                pkce_secret_reference=data.get("pkce_secret_reference"),
                redirect_uri_hash=data["redirect_uri_hash"],
                status=data.get("status", "PENDING"),
                expires_at=data["expires_at"],
                used_at=data.get("used_at"),
                error_code=data.get("error_code"),
                created_at=now,
                updated_at=now,
            )
            db.add(record)
            db.commit()
            db.refresh(record)
            return self.session_to_dict(record)
        except IntegrityError as exc:
            db.rollback()
            error = MarketplaceOAuthSessionConflictError(
                "Sessão OAuth duplicada"
            )
            error.__cause__ = exc
            raise error
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def get_session(self, oauth_session_id: str) -> dict[str, Any] | None:
        db = self.session_factory()
        try:
            record = (
                db.query(MarketplaceOAuthSessionModel)
                .filter(
                    MarketplaceOAuthSessionModel.oauth_session_id
                    == oauth_session_id
                )
                .one_or_none()
            )
            return self.session_to_dict(record) if record else None
        finally:
            db.close()

    def get_by_state_hash(self, state_hash: str) -> dict[str, Any] | None:
        db = self.session_factory()
        try:
            record = (
                db.query(MarketplaceOAuthSessionModel)
                .filter(MarketplaceOAuthSessionModel.state_hash == state_hash)
                .one_or_none()
            )
            return self.session_to_dict(record) if record else None
        finally:
            db.close()

    def transition_session(
        self,
        oauth_session_id: str,
        *,
        expected_status: str,
        target_status: str,
        error_code: str | None = None,
        used_at: datetime | None = None,
    ) -> dict[str, Any]:
        db = self.session_factory()
        try:
            record = (
                db.query(MarketplaceOAuthSessionModel)
                .filter(
                    MarketplaceOAuthSessionModel.oauth_session_id
                    == oauth_session_id
                )
                .with_for_update()
                .one_or_none()
            )
            if record is None:
                raise MarketplaceOAuthSessionNotFoundError(
                    "Sessão OAuth não encontrada"
                )
            if record.status != expected_status:
                raise MarketplaceOAuthSessionConflictError(
                    "Sessão OAuth não está no estado esperado"
                )
            record.status = target_status
            record.error_code = error_code
            record.used_at = used_at
            record.updated_at = utc_now()
            db.commit()
            db.refresh(record)
            return self.session_to_dict(record)
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def mark_used(self, oauth_session_id: str) -> dict[str, Any]:
        return self.transition_session(
            oauth_session_id,
            expected_status="PENDING",
            target_status="USED",
            used_at=utc_now(),
        )

    def mark_failed(
        self,
        oauth_session_id: str,
        error_code: str,
    ) -> dict[str, Any]:
        return self.transition_session(
            oauth_session_id,
            expected_status="PENDING",
            target_status="FAILED",
            error_code=error_code,
        )

    def mark_expired(self, oauth_session_id: str) -> dict[str, Any]:
        return self.transition_session(
            oauth_session_id,
            expected_status="PENDING",
            target_status="EXPIRED",
            error_code="OAUTH_SESSION_EXPIRED",
        )

    def cancel(self, oauth_session_id: str) -> dict[str, Any]:
        return self.transition_session(
            oauth_session_id,
            expected_status="PENDING",
            target_status="CANCELLED",
            error_code="OAUTH_SESSION_CANCELLED",
        )

    @staticmethod
    def public_session(record: dict[str, Any]) -> dict[str, Any]:
        return {
            "oauth_session_id": record["oauth_session_id"],
            "marketplace": record["marketplace"],
            "status": record["status"],
            "expires_at": record["expires_at"],
            "used_at": record["used_at"],
            "error_code": record["error_code"],
            "created_at": record["created_at"],
            "updated_at": record["updated_at"],
        }

    @staticmethod
    def session_to_dict(record: MarketplaceOAuthSessionModel) -> dict[str, Any]:
        return {
            "id": record.id,
            "oauth_session_id": record.oauth_session_id,
            "marketplace": record.marketplace,
            "state_hash": record.state_hash,
            "pkce_secret_reference": record.pkce_secret_reference,
            "redirect_uri_hash": record.redirect_uri_hash,
            "status": record.status,
            "expires_at": (
                record.expires_at.isoformat() if record.expires_at else None
            ),
            "used_at": record.used_at.isoformat() if record.used_at else None,
            "error_code": record.error_code,
            "created_at": (
                record.created_at.isoformat() if record.created_at else None
            ),
            "updated_at": (
                record.updated_at.isoformat() if record.updated_at else None
            ),
        }

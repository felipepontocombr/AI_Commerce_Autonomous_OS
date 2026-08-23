from __future__ import annotations

from datetime import datetime
from datetime import timedelta
from datetime import timezone
from typing import Any

from sqlalchemy import func

from app.database.connection import SessionLocal
from app.models.marketplace_connector import MarketplaceConnectorAccountModel
from app.models.marketplace_connector import MarketplaceSyncCursorModel
from app.models.marketplace_connector import MarketplaceSyncDeadLetterModel
from app.models.marketplace_connector import MarketplaceSyncRunModel


def utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class MarketplaceConnectorRepository:
    def __init__(self, session_factory=SessionLocal):
        self.session_factory = session_factory

    def create_account(self, data: dict[str, Any]) -> dict[str, Any]:
        db = self.session_factory()
        now = utc_now()
        try:
            record = MarketplaceConnectorAccountModel(
                account_id=data["account_id"],
                marketplace=data["marketplace"],
                display_name=data["display_name"],
                external_account_id=data.get("external_account_id"),
                connector_type=data.get("connector_type", "mock"),
                credential_reference=data.get("credential_reference"),
                settings_json=data.get("settings") or {},
                status=data.get("status", "ACTIVE"),
                sync_enabled=data.get("sync_enabled", True),
                sync_interval_minutes=data.get("sync_interval_minutes", 60),
                rate_limit_requests=data.get("rate_limit_requests", 60),
                rate_limit_window_seconds=data.get(
                    "rate_limit_window_seconds", 60
                ),
                consecutive_failures=data.get("consecutive_failures", 0),
                last_error_code=data.get("last_error_code"),
                last_error_at=data.get("last_error_at"),
                next_sync_at=(
                    data["next_sync_at"]
                    if "next_sync_at" in data
                    else now
                ),
                created_at=now,
                updated_at=now,
            )
            db.add(record)
            db.commit()
            db.refresh(record)
            return self.account_to_dict(record)
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def update_account(
        self,
        account_id: str,
        changes: dict[str, Any],
    ) -> dict[str, Any] | None:
        db = self.session_factory()
        try:
            record = (
                db.query(MarketplaceConnectorAccountModel)
                .filter(
                    MarketplaceConnectorAccountModel.account_id == account_id
                )
                .one_or_none()
            )
            if record is None:
                return None

            field_map = {
                "display_name": "display_name",
                "external_account_id": "external_account_id",
                "connector_type": "connector_type",
                "credential_reference": "credential_reference",
                "settings": "settings_json",
                "status": "status",
                "sync_enabled": "sync_enabled",
                "sync_interval_minutes": "sync_interval_minutes",
                "rate_limit_requests": "rate_limit_requests",
                "rate_limit_window_seconds": "rate_limit_window_seconds",
                "consecutive_failures": "consecutive_failures",
                "last_error_code": "last_error_code",
                "last_error_at": "last_error_at",
                "next_sync_at": "next_sync_at",
            }
            for input_field, model_field in field_map.items():
                if input_field in changes:
                    setattr(record, model_field, changes[input_field])
            record.updated_at = utc_now()
            db.commit()
            db.refresh(record)
            return self.account_to_dict(record)
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def get_account(self, account_id: str) -> dict[str, Any] | None:
        db = self.session_factory()
        try:
            record = (
                db.query(MarketplaceConnectorAccountModel)
                .filter(
                    MarketplaceConnectorAccountModel.account_id == account_id
                )
                .one_or_none()
            )
            return self.account_to_dict(record) if record else None
        finally:
            db.close()

    def get_account_by_external(
        self,
        *,
        marketplace: str,
        external_account_id: str,
        connector_type: str | None = None,
    ) -> dict[str, Any] | None:
        db = self.session_factory()
        try:
            query = db.query(MarketplaceConnectorAccountModel).filter(
                MarketplaceConnectorAccountModel.marketplace == marketplace,
                MarketplaceConnectorAccountModel.external_account_id
                == external_account_id,
            )
            if connector_type:
                query = query.filter(
                    MarketplaceConnectorAccountModel.connector_type
                    == connector_type
                )
            record = (
                query.order_by(
                    MarketplaceConnectorAccountModel.updated_at.desc(),
                    MarketplaceConnectorAccountModel.id.desc(),
                )
                .limit(1)
                .one_or_none()
            )
            return self.account_to_dict(record) if record else None
        finally:
            db.close()

    def list_accounts(
        self,
        marketplace: str | None = None,
        status: str | None = None,
        sync_enabled: bool | None = None,
        limit: int = 500,
    ) -> list[dict[str, Any]]:
        db = self.session_factory()
        try:
            query = db.query(MarketplaceConnectorAccountModel)
            if marketplace:
                query = query.filter(
                    MarketplaceConnectorAccountModel.marketplace == marketplace
                )
            if status:
                query = query.filter(
                    MarketplaceConnectorAccountModel.status == status
                )
            if sync_enabled is not None:
                query = query.filter(
                    MarketplaceConnectorAccountModel.sync_enabled
                    == sync_enabled
                )
            records = (
                query.order_by(
                    MarketplaceConnectorAccountModel.created_at.desc(),
                    MarketplaceConnectorAccountModel.id.desc(),
                )
                .limit(limit)
                .all()
            )
            return [self.account_to_dict(record) for record in records]
        finally:
            db.close()

    def list_due_accounts(
        self,
        now: datetime | None = None,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        db = self.session_factory()
        now = now or utc_now()
        try:
            records = (
                db.query(MarketplaceConnectorAccountModel)
                .filter(
                    MarketplaceConnectorAccountModel.status == "ACTIVE",
                    MarketplaceConnectorAccountModel.sync_enabled.is_(True),
                    (
                        MarketplaceConnectorAccountModel.next_sync_at.is_(None)
                        | (MarketplaceConnectorAccountModel.next_sync_at <= now)
                    ),
                )
                .order_by(
                    MarketplaceConnectorAccountModel.next_sync_at.asc(),
                    MarketplaceConnectorAccountModel.id.asc(),
                )
                .limit(limit)
                .all()
            )
            return [self.account_to_dict(record) for record in records]
        finally:
            db.close()

    def mark_account_sync_result(
        self,
        account_id: str,
        completed_at: datetime,
        interval_minutes: int,
        success: bool,
        error_code: str | None = None,
    ) -> dict[str, Any] | None:
        db = self.session_factory()
        try:
            record = (
                db.query(MarketplaceConnectorAccountModel)
                .filter(
                    MarketplaceConnectorAccountModel.account_id == account_id
                )
                .one_or_none()
            )
            if record is None:
                return None

            if success:
                record.consecutive_failures = 0
                record.last_error_code = None
                record.last_error_at = None
                record.last_sync_at = completed_at
                delay_minutes = interval_minutes
            else:
                record.consecutive_failures = int(
                    record.consecutive_failures or 0
                ) + 1
                record.last_error_code = error_code
                record.last_error_at = completed_at
                multiplier = 2 ** min(record.consecutive_failures, 5)
                delay_minutes = min(interval_minutes * multiplier, 1440)

            record.next_sync_at = completed_at + timedelta(
                minutes=delay_minutes
            )
            record.updated_at = completed_at
            db.commit()
            db.refresh(record)
            return self.account_to_dict(record)
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def get_cursor(self, account_id: str) -> dict[str, Any]:
        db = self.session_factory()
        try:
            record = (
                db.query(MarketplaceSyncCursorModel)
                .filter(MarketplaceSyncCursorModel.account_id == account_id)
                .one_or_none()
            )
            if record is None:
                return {
                    "account_id": account_id,
                    "cursor_value": None,
                    "cursor_state": {},
                    "last_event_at": None,
                    "last_snapshot_version": None,
                    "last_successful_sync_at": None,
                    "updated_at": None,
                }
            return self.cursor_to_dict(record)
        finally:
            db.close()

    def upsert_cursor(
        self,
        account_id: str,
        cursor_value: str | None,
        cursor_state: dict[str, Any],
        last_event_at: datetime | None = None,
        last_snapshot_version: int | None = None,
        last_successful_sync_at: datetime | None = None,
    ) -> dict[str, Any]:
        db = self.session_factory()
        now = utc_now()
        try:
            record = (
                db.query(MarketplaceSyncCursorModel)
                .filter(MarketplaceSyncCursorModel.account_id == account_id)
                .one_or_none()
            )
            if record is None:
                record = MarketplaceSyncCursorModel(account_id=account_id)
                db.add(record)
            record.cursor_value = cursor_value
            record.cursor_state = cursor_state or {}
            if last_event_at is not None:
                record.last_event_at = last_event_at
            if last_snapshot_version is not None:
                record.last_snapshot_version = last_snapshot_version
            if last_successful_sync_at is not None:
                record.last_successful_sync_at = last_successful_sync_at
            record.updated_at = now
            db.commit()
            db.refresh(record)
            return self.cursor_to_dict(record)
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def create_run(self, data: dict[str, Any]) -> dict[str, Any]:
        db = self.session_factory()
        try:
            record = MarketplaceSyncRunModel(
                sync_run_id=data["sync_run_id"],
                account_id=data["account_id"],
                marketplace=data["marketplace"],
                connector_type=data["connector_type"],
                trigger_source=data.get("trigger_source", "manual"),
                dry_run=data.get("dry_run", False),
                status=data.get("status", "RUNNING"),
                cursor_before=data.get("cursor_before") or {},
                cursor_after=data.get("cursor_after"),
                fetched_count=data.get("fetched_count", 0),
                accepted_count=data.get("accepted_count", 0),
                duplicate_count=data.get("duplicate_count", 0),
                rejected_count=data.get("rejected_count", 0),
                request_count=data.get("request_count", 0),
                rate_limit_remaining=data.get("rate_limit_remaining"),
                error_code=data.get("error_code"),
                error_message=data.get("error_message"),
                details_json=data.get("details") or {},
                started_at=data.get("started_at") or utc_now(),
                completed_at=data.get("completed_at"),
            )
            db.add(record)
            db.commit()
            db.refresh(record)
            return self.run_to_dict(record)
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def update_run(
        self,
        sync_run_id: str,
        changes: dict[str, Any],
    ) -> dict[str, Any] | None:
        db = self.session_factory()
        try:
            record = (
                db.query(MarketplaceSyncRunModel)
                .filter(MarketplaceSyncRunModel.sync_run_id == sync_run_id)
                .one_or_none()
            )
            if record is None:
                return None
            field_map = {
                "status": "status",
                "cursor_after": "cursor_after",
                "fetched_count": "fetched_count",
                "accepted_count": "accepted_count",
                "duplicate_count": "duplicate_count",
                "rejected_count": "rejected_count",
                "request_count": "request_count",
                "rate_limit_remaining": "rate_limit_remaining",
                "error_code": "error_code",
                "error_message": "error_message",
                "details": "details_json",
                "completed_at": "completed_at",
            }
            for input_field, model_field in field_map.items():
                if input_field in changes:
                    setattr(record, model_field, changes[input_field])
            db.commit()
            db.refresh(record)
            return self.run_to_dict(record)
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def get_run(self, sync_run_id: str) -> dict[str, Any] | None:
        db = self.session_factory()
        try:
            record = (
                db.query(MarketplaceSyncRunModel)
                .filter(MarketplaceSyncRunModel.sync_run_id == sync_run_id)
                .one_or_none()
            )
            return self.run_to_dict(record) if record else None
        finally:
            db.close()

    def recover_stale_runs(
        self,
        account_id: str,
        before: datetime,
    ) -> int:
        db = self.session_factory()
        now = utc_now()
        try:
            records = (
                db.query(MarketplaceSyncRunModel)
                .filter(
                    MarketplaceSyncRunModel.account_id == account_id,
                    MarketplaceSyncRunModel.status == "RUNNING",
                    MarketplaceSyncRunModel.started_at < before,
                )
                .all()
            )
            for record in records:
                record.status = "FAILED"
                record.error_code = "STALE_SYNC_RECOVERED"
                record.error_message = (
                    "Execução RUNNING antiga foi encerrada para liberar nova sincronização"
                )
                record.completed_at = now
            db.commit()
            return len(records)
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def find_running(self, account_id: str) -> dict[str, Any] | None:
        db = self.session_factory()
        try:
            record = (
                db.query(MarketplaceSyncRunModel)
                .filter(
                    MarketplaceSyncRunModel.account_id == account_id,
                    MarketplaceSyncRunModel.status == "RUNNING",
                )
                .order_by(MarketplaceSyncRunModel.started_at.desc())
                .first()
            )
            return self.run_to_dict(record) if record else None
        finally:
            db.close()

    def request_usage_since(
        self,
        account_id: str,
        since: datetime,
    ) -> int:
        db = self.session_factory()
        try:
            total = (
                db.query(func.coalesce(func.sum(MarketplaceSyncRunModel.request_count), 0))
                .filter(
                    MarketplaceSyncRunModel.account_id == account_id,
                    MarketplaceSyncRunModel.started_at >= since,
                    MarketplaceSyncRunModel.status.in_(
                        ["SUCCESS", "PARTIAL", "DRY_RUN", "FAILED"]
                    ),
                )
                .scalar()
            )
            return int(total or 0)
        finally:
            db.close()

    def list_runs(
        self,
        account_id: str | None = None,
        marketplace: str | None = None,
        status: str | None = None,
        limit: int = 500,
    ) -> list[dict[str, Any]]:
        db = self.session_factory()
        try:
            query = db.query(MarketplaceSyncRunModel)
            if account_id:
                query = query.filter(
                    MarketplaceSyncRunModel.account_id == account_id
                )
            if marketplace:
                query = query.filter(
                    MarketplaceSyncRunModel.marketplace == marketplace
                )
            if status:
                query = query.filter(MarketplaceSyncRunModel.status == status)
            records = (
                query.order_by(
                    MarketplaceSyncRunModel.started_at.desc(),
                    MarketplaceSyncRunModel.id.desc(),
                )
                .limit(limit)
                .all()
            )
            return [self.run_to_dict(record) for record in records]
        finally:
            db.close()

    def upsert_dead_letter(self, data: dict[str, Any]) -> dict[str, Any]:
        db = self.session_factory()
        now = utc_now()
        try:
            record = (
                db.query(MarketplaceSyncDeadLetterModel)
                .filter(
                    MarketplaceSyncDeadLetterModel.dead_letter_key
                    == data["dead_letter_key"]
                )
                .one_or_none()
            )
            if record is None:
                record = MarketplaceSyncDeadLetterModel(
                    dead_letter_id=data["dead_letter_id"],
                    dead_letter_key=data["dead_letter_key"],
                    account_id=data["account_id"],
                    sync_run_id=data.get("sync_run_id"),
                    marketplace=data["marketplace"],
                    external_event_id=data.get("external_event_id"),
                    event_payload=data.get("event_payload") or {},
                    error_code=data.get("error_code"),
                    error_message=data.get("error_message"),
                    retry_count=0,
                    status="OPEN",
                    next_retry_at=data.get("next_retry_at"),
                    created_at=now,
                    updated_at=now,
                )
                db.add(record)
            else:
                record.sync_run_id = data.get("sync_run_id")
                record.event_payload = data.get("event_payload") or {}
                record.error_code = data.get("error_code")
                record.error_message = data.get("error_message")
                record.status = "OPEN"
                record.next_retry_at = data.get("next_retry_at")
                record.updated_at = now
            db.commit()
            db.refresh(record)
            return self.dead_letter_to_dict(record)
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def get_dead_letter(self, dead_letter_id: str) -> dict[str, Any] | None:
        db = self.session_factory()
        try:
            record = (
                db.query(MarketplaceSyncDeadLetterModel)
                .filter(
                    MarketplaceSyncDeadLetterModel.dead_letter_id
                    == dead_letter_id
                )
                .one_or_none()
            )
            return self.dead_letter_to_dict(record) if record else None
        finally:
            db.close()

    def list_dead_letters(
        self,
        account_id: str | None = None,
        status: str | None = None,
        limit: int = 500,
    ) -> list[dict[str, Any]]:
        db = self.session_factory()
        try:
            query = db.query(MarketplaceSyncDeadLetterModel)
            if account_id:
                query = query.filter(
                    MarketplaceSyncDeadLetterModel.account_id == account_id
                )
            if status:
                query = query.filter(
                    MarketplaceSyncDeadLetterModel.status == status
                )
            records = (
                query.order_by(
                    MarketplaceSyncDeadLetterModel.created_at.desc(),
                    MarketplaceSyncDeadLetterModel.id.desc(),
                )
                .limit(limit)
                .all()
            )
            return [self.dead_letter_to_dict(record) for record in records]
        finally:
            db.close()

    def due_dead_letters(
        self,
        now: datetime | None = None,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        db = self.session_factory()
        now = now or utc_now()
        try:
            records = (
                db.query(MarketplaceSyncDeadLetterModel)
                .filter(
                    MarketplaceSyncDeadLetterModel.status == "OPEN",
                    (
                        MarketplaceSyncDeadLetterModel.next_retry_at.is_(None)
                        | (MarketplaceSyncDeadLetterModel.next_retry_at <= now)
                    ),
                )
                .order_by(
                    MarketplaceSyncDeadLetterModel.next_retry_at.asc(),
                    MarketplaceSyncDeadLetterModel.id.asc(),
                )
                .limit(limit)
                .all()
            )
            return [self.dead_letter_to_dict(record) for record in records]
        finally:
            db.close()

    def record_dead_letter_retry(
        self,
        dead_letter_id: str,
        resolved: bool,
        error_code: str | None = None,
        error_message: str | None = None,
        next_retry_at: datetime | None = None,
    ) -> dict[str, Any] | None:
        db = self.session_factory()
        now = utc_now()
        try:
            record = (
                db.query(MarketplaceSyncDeadLetterModel)
                .filter(
                    MarketplaceSyncDeadLetterModel.dead_letter_id
                    == dead_letter_id
                )
                .one_or_none()
            )
            if record is None:
                return None
            record.retry_count = int(record.retry_count or 0) + 1
            record.error_code = error_code
            record.error_message = error_message
            record.updated_at = now
            if resolved:
                record.status = "RESOLVED"
                record.resolved_at = now
                record.next_retry_at = None
            else:
                record.status = "OPEN"
                record.next_retry_at = next_retry_at
            db.commit()
            db.refresh(record)
            return self.dead_letter_to_dict(record)
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def set_dead_letter_status(
        self,
        dead_letter_id: str,
        status: str,
    ) -> dict[str, Any] | None:
        db = self.session_factory()
        now = utc_now()
        try:
            record = (
                db.query(MarketplaceSyncDeadLetterModel)
                .filter(
                    MarketplaceSyncDeadLetterModel.dead_letter_id
                    == dead_letter_id
                )
                .one_or_none()
            )
            if record is None:
                return None
            record.status = status
            record.updated_at = now
            record.resolved_at = now if status == "RESOLVED" else None
            record.next_retry_at = None if status != "OPEN" else record.next_retry_at
            db.commit()
            db.refresh(record)
            return self.dead_letter_to_dict(record)
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    @staticmethod
    def account_to_dict(record: MarketplaceConnectorAccountModel) -> dict[str, Any]:
        return {
            "id": record.id,
            "account_id": record.account_id,
            "marketplace": record.marketplace,
            "display_name": record.display_name,
            "external_account_id": record.external_account_id,
            "connector_type": record.connector_type,
            "credential_reference": record.credential_reference,
            "settings": record.settings_json or {},
            "status": record.status,
            "sync_enabled": bool(record.sync_enabled),
            "sync_interval_minutes": record.sync_interval_minutes,
            "rate_limit_requests": record.rate_limit_requests,
            "rate_limit_window_seconds": record.rate_limit_window_seconds,
            "consecutive_failures": record.consecutive_failures,
            "last_error_code": record.last_error_code,
            "last_error_at": (
                record.last_error_at.isoformat()
                if record.last_error_at
                else None
            ),
            "last_sync_at": (
                record.last_sync_at.isoformat() if record.last_sync_at else None
            ),
            "next_sync_at": (
                record.next_sync_at.isoformat() if record.next_sync_at else None
            ),
            "created_at": record.created_at.isoformat(),
            "updated_at": record.updated_at.isoformat(),
        }

    @staticmethod
    def cursor_to_dict(record: MarketplaceSyncCursorModel) -> dict[str, Any]:
        return {
            "id": record.id,
            "account_id": record.account_id,
            "cursor_value": record.cursor_value,
            "cursor_state": record.cursor_state or {},
            "last_event_at": (
                record.last_event_at.isoformat() if record.last_event_at else None
            ),
            "last_snapshot_version": record.last_snapshot_version,
            "last_successful_sync_at": (
                record.last_successful_sync_at.isoformat()
                if record.last_successful_sync_at
                else None
            ),
            "updated_at": (
                record.updated_at.isoformat() if record.updated_at else None
            ),
        }

    @staticmethod
    def run_to_dict(record: MarketplaceSyncRunModel) -> dict[str, Any]:
        return {
            "id": record.id,
            "sync_run_id": record.sync_run_id,
            "account_id": record.account_id,
            "marketplace": record.marketplace,
            "connector_type": record.connector_type,
            "trigger_source": record.trigger_source,
            "dry_run": bool(record.dry_run),
            "status": record.status,
            "cursor_before": record.cursor_before or {},
            "cursor_after": record.cursor_after,
            "fetched_count": record.fetched_count,
            "accepted_count": record.accepted_count,
            "duplicate_count": record.duplicate_count,
            "rejected_count": record.rejected_count,
            "request_count": record.request_count,
            "rate_limit_remaining": record.rate_limit_remaining,
            "error_code": record.error_code,
            "error_message": record.error_message,
            "details": record.details_json or {},
            "started_at": record.started_at.isoformat(),
            "completed_at": (
                record.completed_at.isoformat() if record.completed_at else None
            ),
        }


    @staticmethod
    def dead_letter_to_dict(record: MarketplaceSyncDeadLetterModel) -> dict[str, Any]:
        return {
            "id": record.id,
            "dead_letter_id": record.dead_letter_id,
            "dead_letter_key": record.dead_letter_key,
            "account_id": record.account_id,
            "sync_run_id": record.sync_run_id,
            "marketplace": record.marketplace,
            "external_event_id": record.external_event_id,
            "event_payload": record.event_payload or {},
            "error_code": record.error_code,
            "error_message": record.error_message,
            "retry_count": record.retry_count,
            "status": record.status,
            "next_retry_at": (
                record.next_retry_at.isoformat() if record.next_retry_at else None
            ),
            "created_at": record.created_at.isoformat(),
            "updated_at": record.updated_at.isoformat(),
            "resolved_at": (
                record.resolved_at.isoformat() if record.resolved_at else None
            ),
        }

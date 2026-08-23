from __future__ import annotations

from datetime import datetime
import hashlib
import os
from datetime import timedelta
from datetime import timezone
from typing import Any
from uuid import uuid4

from app.connectors.marketplaces.registry import MarketplaceConnectorRegistry
from app.repositories.marketplace_connector_repository import (
    MarketplaceConnectorRepository,
)
from app.schemas.marketplace_connector_schema import (
    MarketplaceConnectorAccountCreate,
)
from app.schemas.marketplace_connector_schema import (
    MarketplaceConnectorAccountUpdate,
)
from app.services.performance_ingestion_service import PerformanceIngestionService
from app.tenancy.scope import activate_tenant_scope
from app.tenancy.scope import current_organization_id
from app.tenancy.scope import reset_tenant_scope
from app.tenancy.scope import tenant_isolation_enabled


def utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def parse_datetime(value):
    if value is None or isinstance(value, datetime):
        return value
    return datetime.fromisoformat(str(value).replace("Z", "+00:00")).replace(
        tzinfo=None
    )


class MarketplaceConnectorService:
    def __init__(
        self,
        repository: MarketplaceConnectorRepository | None = None,
        registry: MarketplaceConnectorRegistry | None = None,
    ):
        self.repository = repository or MarketplaceConnectorRepository()
        self.registry = registry or MarketplaceConnectorRegistry()

    def create_account(self, payload: dict[str, Any]):
        validated = MarketplaceConnectorAccountCreate.model_validate(
            payload
        ).model_dump(mode="json")
        marketplace = str(validated["marketplace"]).strip().lower()
        connector_type = str(
            validated.get("connector_type") or "mock"
        ).strip().lower()
        self.registry.get(marketplace, connector_type)

        data = {
            **validated,
            "account_id": f"mca_{uuid4().hex}",
            "marketplace": marketplace,
            "connector_type": connector_type,
            "status": "ACTIVE",
        }
        if data.get("next_sync_at") is not None:
            data["next_sync_at"] = parse_datetime(data["next_sync_at"])
        return self.repository.create_account(data)

    def update_account(self, account_id: str, payload: dict[str, Any]):
        current = self.get_account(account_id)
        validated_changes = MarketplaceConnectorAccountUpdate.model_validate(
            payload
        ).model_dump(mode="json", exclude_unset=True)
        merged_for_security = {
            "marketplace": current["marketplace"],
            "display_name": validated_changes.get(
                "display_name", current["display_name"]
            ),
            "external_account_id": validated_changes.get(
                "external_account_id", current["external_account_id"]
            ),
            "connector_type": validated_changes.get(
                "connector_type", current["connector_type"]
            ),
            "credential_reference": validated_changes.get(
                "credential_reference", current["credential_reference"]
            ),
            "settings": validated_changes.get(
                "settings", current["settings"]
            ),
            "sync_enabled": validated_changes.get(
                "sync_enabled", current["sync_enabled"]
            ),
            "sync_interval_minutes": validated_changes.get(
                "sync_interval_minutes", current["sync_interval_minutes"]
            ),
            "rate_limit_requests": validated_changes.get(
                "rate_limit_requests", current["rate_limit_requests"]
            ),
            "rate_limit_window_seconds": validated_changes.get(
                "rate_limit_window_seconds",
                current["rate_limit_window_seconds"],
            ),
            "next_sync_at": validated_changes.get(
                "next_sync_at", current["next_sync_at"]
            ),
        }
        MarketplaceConnectorAccountCreate.model_validate(merged_for_security)
        connector_type = merged_for_security["connector_type"]
        self.registry.get(current["marketplace"], connector_type)
        changes = dict(validated_changes)
        if changes.get("next_sync_at") is not None:
            changes["next_sync_at"] = parse_datetime(changes["next_sync_at"])
        updated = self.repository.update_account(account_id, changes)
        if updated is None:
            raise KeyError("Conta de connector não encontrada")
        return updated

    def get_account(self, account_id: str):
        account = self.repository.get_account(account_id)
        if account is None:
            raise KeyError("Conta de connector não encontrada")
        return account

    def list_accounts(self, **filters):
        return self.repository.list_accounts(**filters)

    def set_enabled(self, account_id: str, enabled: bool):
        current = self.get_account(account_id)
        if (
            enabled
            and current["connector_type"] == "api"
            and current["marketplace"] == "mercado_livre"
        ):
            live_enabled = str(
                os.getenv("MARKETPLACE_LIVE_CONNECTORS_ENABLED", "false")
            ).strip().lower() in {"1", "true", "yes", "on"}
            marketplace_enabled = str(
                os.getenv("MERCADO_LIVRE_SYNC_ENABLED", "false")
            ).strip().lower() in {"1", "true", "yes", "on"}
            if not (live_enabled and marketplace_enabled):
                raise ValueError(
                    "Conector API real permanece bloqueado pelas feature flags"
                )
        updated = self.repository.update_account(
            account_id,
            {
                "sync_enabled": enabled,
                "status": "ACTIVE" if enabled else "DISABLED",
                "next_sync_at": utc_now() if enabled else None,
            },
        )
        if updated is None:
            raise KeyError("Conta de connector não encontrada")
        return updated

    def supported(self):
        return self.registry.supported()


class MarketplaceSyncService:
    def __init__(
        self,
        repository: MarketplaceConnectorRepository | None = None,
        ingestion_service: PerformanceIngestionService | None = None,
        registry: MarketplaceConnectorRegistry | None = None,
    ):
        self.repository = repository or MarketplaceConnectorRepository()
        self.ingestion_service = ingestion_service or PerformanceIngestionService()
        self.registry = registry or MarketplaceConnectorRegistry()

    def sync_account(
        self,
        account_id: str,
        dry_run: bool = False,
        limit: int = 100,
        trigger_source: str = "manual",
    ) -> dict[str, Any]:
        account = self.repository.get_account(account_id)
        if account is None:
            raise KeyError("Conta de connector não encontrada")

        self.repository.recover_stale_runs(
            account_id, utc_now() - timedelta(minutes=30)
        )
        existing_run = self.repository.find_running(account_id)
        if existing_run:
            return {
                "mode": "skipped",
                "reason": "SYNC_ALREADY_RUNNING",
                "run": existing_run,
            }

        cursor = self.repository.get_cursor(account_id)
        cursor_before = cursor.get("cursor_state") or {}
        sync_run_id = f"msr_{uuid4().hex}"
        started_at = utc_now()

        if account["status"] != "ACTIVE" or not account["sync_enabled"]:
            run = self.repository.create_run(
                {
                    "sync_run_id": sync_run_id,
                    "account_id": account_id,
                    "marketplace": account["marketplace"],
                    "connector_type": account["connector_type"],
                    "trigger_source": trigger_source,
                    "dry_run": dry_run,
                    "status": "SKIPPED",
                    "cursor_before": cursor_before,
                    "error_code": "ACCOUNT_DISABLED",
                    "error_message": "Conta desabilitada para sincronização",
                    "started_at": started_at,
                    "completed_at": started_at,
                }
            )
            return {"mode": "skipped", "run": run}

        window_start = started_at - timedelta(
            seconds=account["rate_limit_window_seconds"]
        )
        used_requests = self.repository.request_usage_since(
            account_id, window_start
        )
        if used_requests >= account["rate_limit_requests"]:
            self.repository.update_account(
                account_id,
                {
                    "next_sync_at": started_at
                    + timedelta(seconds=account["rate_limit_window_seconds"])
                },
            )
            run = self.repository.create_run(
                {
                    "sync_run_id": sync_run_id,
                    "account_id": account_id,
                    "marketplace": account["marketplace"],
                    "connector_type": account["connector_type"],
                    "trigger_source": trigger_source,
                    "dry_run": dry_run,
                    "status": "RATE_LIMITED",
                    "cursor_before": cursor_before,
                    "request_count": 0,
                    "rate_limit_remaining": 0,
                    "error_code": "CONNECTOR_RATE_LIMITED",
                    "error_message": "Limite local de requests atingido",
                    "started_at": started_at,
                    "completed_at": started_at,
                }
            )
            return {"mode": "rate_limited", "run": run}

        run = self.repository.create_run(
            {
                "sync_run_id": sync_run_id,
                "account_id": account_id,
                "marketplace": account["marketplace"],
                "connector_type": account["connector_type"],
                "trigger_source": trigger_source,
                "dry_run": dry_run,
                "status": "RUNNING",
                "cursor_before": cursor_before,
                "started_at": started_at,
                "rate_limit_remaining": max(
                    0, account["rate_limit_requests"] - used_requests
                ),
            }
        )

        try:
            connector = self.registry.get(
                account["marketplace"], account["connector_type"]
            )
            collection = connector.collect(account, cursor_before, limit)
            events = collection.get("events") or []
            request_count = int(collection.get("request_count") or 0)
            remaining = max(
                0,
                account["rate_limit_requests"]
                - used_requests
                - request_count,
            )

            if dry_run:
                completed_at = utc_now()
                updated_run = self.repository.update_run(
                    sync_run_id,
                    {
                        "status": "DRY_RUN",
                        "cursor_after": collection.get("cursor_after"),
                        "fetched_count": len(events),
                        "request_count": request_count,
                        "rate_limit_remaining": remaining,
                        "details": {
                            "preview_events": events,
                            "has_more": collection.get("has_more", False),
                            "connector_metadata": collection.get(
                                "connector_metadata", {}
                            ),
                            "cursor_committed": False,
                        },
                        "completed_at": completed_at,
                    },
                )
                return {
                    "mode": "dry_run",
                    "account": account,
                    "run": updated_run,
                    "events": events,
                }

            results = []
            dead_letters = []
            counters = {"accepted": 0, "duplicate": 0, "rejected": 0}
            for event in events:
                # Keep the marketplace payload stable across retries. The sync
                # run is already audited by marketplace_sync_runs and each
                # result stores the ingestion_id, so injecting a volatile
                # sync_run_id into event metadata would create a false
                # DUPLICATE_PAYLOAD_MISMATCH on legitimate retries.
                result = self.ingestion_service.ingest(event)
                counters[result["mode"]] += 1
                ingestion = result["ingestion"]
                results.append(
                    {
                        "mode": result["mode"],
                        "ingestion_id": ingestion["ingestion_id"],
                        "status": ingestion["status"],
                        "error_code": ingestion.get("error_code"),
                    }
                )
                if result["mode"] == "rejected":
                    external_event_id = str(
                        event.get("external_event_id")
                        or ingestion["ingestion_id"]
                    )
                    dead_letter_key = hashlib.sha256(
                        (
                            f"{account_id}|{account['marketplace']}|"
                            f"{external_event_id}"
                        ).encode("utf-8")
                    ).hexdigest()
                    dead_letters.append(
                        self.repository.upsert_dead_letter(
                            {
                                "dead_letter_id": f"mdl_{uuid4().hex}",
                                "dead_letter_key": dead_letter_key,
                                "account_id": account_id,
                                "sync_run_id": sync_run_id,
                                "marketplace": account["marketplace"],
                                "external_event_id": external_event_id,
                                "event_payload": event,
                                "error_code": ingestion.get("error_code"),
                                "error_message": ingestion.get("error_message"),
                                "next_retry_at": utc_now()
                                + timedelta(seconds=60),
                            }
                        )
                    )

            completed_at = utc_now()
            status = "SUCCESS" if counters["rejected"] == 0 else "PARTIAL"
            cursor_committed = counters["rejected"] == 0

            if cursor_committed:
                latest_event = events[-1] if events else {}
                self.repository.upsert_cursor(
                    account_id=account_id,
                    cursor_value=collection.get("cursor_value"),
                    cursor_state=collection.get("cursor_after") or cursor_before,
                    last_event_at=parse_datetime(
                        latest_event.get("event_occurred_at")
                    ),
                    last_snapshot_version=(
                        latest_event.get("snapshot_version")
                        if latest_event
                        else cursor.get("last_snapshot_version")
                    ),
                    last_successful_sync_at=completed_at,
                )

            self.repository.mark_account_sync_result(
                account_id,
                completed_at,
                account["sync_interval_minutes"],
                success=(status == "SUCCESS"),
                error_code=(
                    None if status == "SUCCESS" else "INGESTION_REJECTED"
                ),
            )
            updated_run = self.repository.update_run(
                sync_run_id,
                {
                    "status": status,
                    "cursor_after": (
                        collection.get("cursor_after")
                        if cursor_committed
                        else cursor_before
                    ),
                    "fetched_count": len(events),
                    "accepted_count": counters["accepted"],
                    "duplicate_count": counters["duplicate"],
                    "rejected_count": counters["rejected"],
                    "request_count": request_count,
                    "rate_limit_remaining": remaining,
                    "details": {
                        "results": results,
                        "has_more": collection.get("has_more", False),
                        "connector_metadata": collection.get(
                            "connector_metadata", {}
                        ),
                        "cursor_committed": cursor_committed,
                        "dead_letters": [
                            item["dead_letter_id"] for item in dead_letters
                        ],
                    },
                    "completed_at": completed_at,
                },
            )
            return {
                "mode": status.lower(),
                "account": self.repository.get_account(account_id),
                "cursor": self.repository.get_cursor(account_id),
                "run": updated_run,
                "results": results,
            }
        except Exception as error:
            completed_at = utc_now()
            self.repository.mark_account_sync_result(
                account_id,
                completed_at,
                account["sync_interval_minutes"],
                success=False,
                error_code=getattr(
                    error, "code", "CONNECTOR_SYNC_FAILED"
                ),
            )
            updated_run = self.repository.update_run(
                sync_run_id,
                {
                    "status": "FAILED",
                    "error_code": getattr(
                        error, "code", "CONNECTOR_SYNC_FAILED"
                    ),
                    "error_message": str(error),
                    "completed_at": completed_at,
                },
            )
            return {
                "mode": "failed",
                "run": updated_run,
                "error": str(error),
            }

    def sync_due(
        self,
        dry_run: bool = False,
        limit_per_account: int = 100,
        max_accounts: int = 50,
        trigger_source: str = "scheduler",
    ) -> dict[str, Any]:
        if tenant_isolation_enabled() and current_organization_id() is None:
            return self._sync_due_all_tenants(
                dry_run=dry_run,
                limit_per_account=limit_per_account,
                max_accounts=max_accounts,
                trigger_source=trigger_source,
            )
        return self._sync_due_current_scope(
            dry_run=dry_run,
            limit_per_account=limit_per_account,
            max_accounts=max_accounts,
            trigger_source=trigger_source,
        )

    def _sync_due_current_scope(
        self,
        *,
        dry_run: bool,
        limit_per_account: int,
        max_accounts: int,
        trigger_source: str,
    ) -> dict[str, Any]:
        dead_letter_result = self.retry_due_dead_letters(max_items=max_accounts)
        accounts = self.repository.list_due_accounts(limit=max_accounts)
        results = [
            self.sync_account(
                account["account_id"],
                dry_run=dry_run,
                limit=limit_per_account,
                trigger_source=trigger_source,
            )
            for account in accounts
        ]
        return {
            "status": "connector_sync_cycle_completed",
            "dead_letter_retries": dead_letter_result,
            "due_accounts": len(accounts),
            "processed_accounts": len(results),
            "results": results,
        }

    def _sync_due_all_tenants(
        self,
        *,
        dry_run: bool,
        limit_per_account: int,
        max_accounts: int,
        trigger_source: str,
    ) -> dict[str, Any]:
        due_dead_letters = self.repository.due_dead_letters(limit=max_accounts)
        dead_letter_results = []
        skipped_unowned_dead_letters = []
        for item in due_dead_letters:
            organization_id = item.get("organization_id")
            if not organization_id:
                skipped_unowned_dead_letters.append(item["dead_letter_id"])
                continue
            token = activate_tenant_scope(organization_id)
            try:
                dead_letter_results.append(
                    self.retry_dead_letter(item["dead_letter_id"])
                )
            finally:
                reset_tenant_scope(token)

        accounts = self.repository.list_due_accounts(limit=max_accounts)
        results = []
        skipped_unowned_accounts = []
        for account in accounts:
            organization_id = account.get("organization_id")
            if not organization_id:
                skipped_unowned_accounts.append(account["account_id"])
                continue
            token = activate_tenant_scope(organization_id)
            try:
                results.append(
                    self.sync_account(
                        account["account_id"],
                        dry_run=dry_run,
                        limit=limit_per_account,
                        trigger_source=trigger_source,
                    )
                )
            finally:
                reset_tenant_scope(token)

        return {
            "status": "connector_sync_cycle_completed_tenant_aware",
            "dead_letter_retries": {
                "due": len(due_dead_letters),
                "processed": len(dead_letter_results),
                "skipped_unowned": skipped_unowned_dead_letters,
                "results": dead_letter_results,
            },
            "due_accounts": len(accounts),
            "processed_accounts": len(results),
            "skipped_unowned_accounts": skipped_unowned_accounts,
            "results": results,
        }

    def retry_dead_letter(self, dead_letter_id: str) -> dict[str, Any]:
        dead_letter = self.repository.get_dead_letter(dead_letter_id)
        if dead_letter is None:
            raise KeyError("Dead letter não encontrada")
        if dead_letter["status"] != "OPEN":
            return {
                "mode": "skipped",
                "reason": "DEAD_LETTER_NOT_OPEN",
                "dead_letter": dead_letter,
            }

        result = self.ingestion_service.ingest(
            dead_letter["event_payload"]
        )
        resolved = result["mode"] in {"accepted", "duplicate"}
        next_retry_at = None
        if not resolved:
            retry_number = int(dead_letter["retry_count"] or 0) + 1
            delay_seconds = min(60 * (2 ** min(retry_number, 6)), 3600)
            next_retry_at = utc_now() + timedelta(seconds=delay_seconds)

        updated = self.repository.record_dead_letter_retry(
            dead_letter_id,
            resolved=resolved,
            error_code=result["ingestion"].get("error_code"),
            error_message=result["ingestion"].get("error_message"),
            next_retry_at=next_retry_at,
        )
        return {
            "mode": "resolved" if resolved else "retry_failed",
            "ingestion": result["ingestion"],
            "dead_letter": updated,
        }

    def retry_due_dead_letters(self, max_items: int = 100):
        due = self.repository.due_dead_letters(limit=max_items)
        results = [
            self.retry_dead_letter(item["dead_letter_id"])
            for item in due
        ]
        return {
            "due": len(due),
            "processed": len(results),
            "results": results,
        }

    def list_dead_letters(self, **filters):
        return self.repository.list_dead_letters(**filters)

    def get_dead_letter(self, dead_letter_id: str):
        record = self.repository.get_dead_letter(dead_letter_id)
        if record is None:
            raise KeyError("Dead letter não encontrada")
        return record

    def set_dead_letter_status(self, dead_letter_id: str, status: str):
        record = self.repository.set_dead_letter_status(
            dead_letter_id, status
        )
        if record is None:
            raise KeyError("Dead letter não encontrada")
        return record

    def get_cursor(self, account_id: str):
        if self.repository.get_account(account_id) is None:
            raise KeyError("Conta de connector não encontrada")
        return self.repository.get_cursor(account_id)

    def get_run(self, sync_run_id: str):
        run = self.repository.get_run(sync_run_id)
        if run is None:
            raise KeyError("Execução de sincronização não encontrada")
        return run

    def list_runs(self, **filters):
        return self.repository.list_runs(**filters)

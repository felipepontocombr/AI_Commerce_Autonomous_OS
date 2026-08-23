from fastapi import APIRouter
from fastapi import HTTPException
from fastapi import Query

from app.schemas.marketplace_connector_schema import (
    MarketplaceConnectorAccountCreate,
)
from app.schemas.marketplace_connector_schema import (
    MarketplaceConnectorAccountUpdate,
)
from app.schemas.marketplace_connector_schema import MarketplaceSyncDueRequest
from app.schemas.marketplace_connector_schema import MarketplaceSyncRequest
from app.services.marketplace_connector_service import (
    MarketplaceConnectorService,
)
from app.services.marketplace_connector_service import MarketplaceSyncService
from app.tenancy.rbac import Permission, enforce_current_permission


router = APIRouter(
    prefix="/marketplace-connectors",
    tags=["Marketplace Connectors"],
)
connector_service = MarketplaceConnectorService()
sync_service = MarketplaceSyncService(
    repository=connector_service.repository,
    registry=connector_service.registry,
)


def _dump(model, exclude_unset=False):
    return model.model_dump(mode="json", exclude_unset=exclude_unset)


def _not_found(error: KeyError):
    raise HTTPException(status_code=404, detail=str(error).strip("'"))


@router.get("/supported")
def supported_connectors():
    enforce_current_permission(Permission.MARKETPLACE_READ)
    return {"status": "success", "data": connector_service.supported()}


@router.post("/accounts")
def create_account(payload: MarketplaceConnectorAccountCreate):
    enforce_current_permission(Permission.MARKETPLACE_MANAGE)
    try:
        account = connector_service.create_account(_dump(payload))
        return {"status": "success", "data": account}
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@router.get("/accounts")
def list_accounts(
    marketplace: str | None = None,
    status: str | None = None,
    sync_enabled: bool | None = None,
    limit: int = Query(default=500, ge=1, le=5000),
):
    enforce_current_permission(Permission.MARKETPLACE_READ)
    accounts = connector_service.list_accounts(
        marketplace=marketplace.lower() if marketplace else None,
        status=status.upper() if status else None,
        sync_enabled=sync_enabled,
        limit=limit,
    )
    return {"status": "success", "total": len(accounts), "data": accounts}


@router.get("/accounts/{account_id}")
def get_account(account_id: str):
    enforce_current_permission(Permission.MARKETPLACE_READ)
    try:
        return {
            "status": "success",
            "data": connector_service.get_account(account_id),
        }
    except KeyError as error:
        _not_found(error)


@router.put("/accounts/{account_id}")
def update_account(
    account_id: str,
    payload: MarketplaceConnectorAccountUpdate,
):
    enforce_current_permission(Permission.MARKETPLACE_MANAGE)
    try:
        account = connector_service.update_account(
            account_id,
            _dump(payload, exclude_unset=True),
        )
        return {"status": "success", "data": account}
    except KeyError as error:
        _not_found(error)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@router.post("/accounts/{account_id}/enable")
def enable_account(account_id: str):
    enforce_current_permission(Permission.MARKETPLACE_MANAGE)
    try:
        return {
            "status": "success",
            "data": connector_service.set_enabled(account_id, True),
        }
    except KeyError as error:
        _not_found(error)
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error


@router.post("/accounts/{account_id}/disable")
def disable_account(account_id: str):
    enforce_current_permission(Permission.MARKETPLACE_MANAGE)
    try:
        return {
            "status": "success",
            "data": connector_service.set_enabled(account_id, False),
        }
    except KeyError as error:
        _not_found(error)


@router.post("/accounts/{account_id}/sync")
def sync_account(account_id: str, payload: MarketplaceSyncRequest):
    enforce_current_permission(Permission.MARKETPLACE_SYNC)
    try:
        return sync_service.sync_account(
            account_id,
            dry_run=payload.dry_run,
            limit=payload.limit,
            trigger_source=payload.trigger_source,
        )
    except KeyError as error:
        _not_found(error)


@router.get("/accounts/{account_id}/cursor")
def account_cursor(account_id: str):
    enforce_current_permission(Permission.MARKETPLACE_READ)
    try:
        return {"status": "success", "data": sync_service.get_cursor(account_id)}
    except KeyError as error:
        _not_found(error)


@router.post("/sync-due")
def sync_due(payload: MarketplaceSyncDueRequest):
    enforce_current_permission(Permission.MARKETPLACE_SYNC)
    return sync_service.sync_due(
        dry_run=payload.dry_run,
        limit_per_account=payload.limit_per_account,
        max_accounts=payload.max_accounts,
        trigger_source="scheduler",
    )


@router.get("/dead-letters")
def list_dead_letters(
    account_id: str | None = None,
    status: str | None = None,
    limit: int = Query(default=500, ge=1, le=5000),
):
    enforce_current_permission(Permission.MARKETPLACE_READ)
    records = sync_service.list_dead_letters(
        account_id=account_id,
        status=status.upper() if status else None,
        limit=limit,
    )
    return {"status": "success", "total": len(records), "data": records}


@router.post("/dead-letters/retry-due")
def retry_due_dead_letters(
    max_items: int = Query(default=100, ge=1, le=1000),
):
    enforce_current_permission(Permission.MARKETPLACE_SYNC)
    return sync_service.retry_due_dead_letters(max_items=max_items)


@router.get("/dead-letters/{dead_letter_id}")
def get_dead_letter(dead_letter_id: str):
    enforce_current_permission(Permission.MARKETPLACE_READ)
    try:
        return {
            "status": "success",
            "data": sync_service.get_dead_letter(dead_letter_id),
        }
    except KeyError as error:
        _not_found(error)


@router.post("/dead-letters/{dead_letter_id}/retry")
def retry_dead_letter(dead_letter_id: str):
    enforce_current_permission(Permission.MARKETPLACE_SYNC)
    try:
        return sync_service.retry_dead_letter(dead_letter_id)
    except KeyError as error:
        _not_found(error)


@router.post("/dead-letters/{dead_letter_id}/resolve")
def resolve_dead_letter(dead_letter_id: str):
    enforce_current_permission(Permission.MARKETPLACE_MANAGE)
    try:
        return {
            "status": "success",
            "data": sync_service.set_dead_letter_status(
                dead_letter_id, "RESOLVED"
            ),
        }
    except KeyError as error:
        _not_found(error)


@router.post("/dead-letters/{dead_letter_id}/ignore")
def ignore_dead_letter(dead_letter_id: str):
    enforce_current_permission(Permission.MARKETPLACE_MANAGE)
    try:
        return {
            "status": "success",
            "data": sync_service.set_dead_letter_status(
                dead_letter_id, "IGNORED"
            ),
        }
    except KeyError as error:
        _not_found(error)


@router.get("/sync-runs")
def list_sync_runs(
    account_id: str | None = None,
    marketplace: str | None = None,
    status: str | None = None,
    limit: int = Query(default=500, ge=1, le=5000),
):
    enforce_current_permission(Permission.MARKETPLACE_READ)
    runs = sync_service.list_runs(
        account_id=account_id,
        marketplace=marketplace.lower() if marketplace else None,
        status=status.upper() if status else None,
        limit=limit,
    )
    return {"status": "success", "total": len(runs), "data": runs}


@router.get("/sync-runs/{sync_run_id}")
def get_sync_run(sync_run_id: str):
    enforce_current_permission(Permission.MARKETPLACE_READ)
    try:
        return {"status": "success", "data": sync_service.get_run(sync_run_id)}
    except KeyError as error:
        _not_found(error)

from __future__ import annotations

from functools import lru_cache
import os

from fastapi import APIRouter
from fastapi import HTTPException
from fastapi import Query

from app.connectors.oauth.simulated_transport import SimulatedOAuthTransport
from app.repositories.marketplace_connector_repository import (
    MarketplaceConnectorRepository,
)
from app.repositories.marketplace_oauth_repository import (
    MarketplaceOAuthRepository,
)
from app.schemas.marketplace_oauth_schema import (
    MarketplaceOAuthDisconnectRequest,
)
from app.schemas.marketplace_oauth_schema import MarketplaceOAuthRefreshRequest
from app.schemas.marketplace_oauth_schema import MarketplaceOAuthStartRequest
from app.services.marketplace_oauth_service import MarketplaceOAuthError
from app.services.marketplace_oauth_service import MarketplaceOAuthService
from app.services.marketplace_oauth_service import OAUTH_ENABLED_ENV
from app.services.marketplace_oauth_service import OAUTH_TRANSPORT_ENV
from app.services.runtime_secret_service import RuntimeSecretStore


router = APIRouter(
    prefix="/marketplace-oauth",
    tags=["Marketplace OAuth"],
)


# Transporte simulado único durante o ciclo da aplicação.
#
# Necessário para homologação:
# START e CALLBACK precisam compartilhar
# a mesma memória interna de authorization codes.
_simulated_transport = SimulatedOAuthTransport()


def _is_true(value: str | None) -> bool:
    return str(value or "").strip().lower() in {
        "1",
        "true",
        "yes",
        "on",
    }


def _require_simulated_oauth_enabled() -> None:
    if not _is_true(os.getenv(OAUTH_ENABLED_ENV)):
        raise HTTPException(
            status_code=503,
            detail="OAuth do Mercado Livre está desabilitado",
        )

    transport = os.getenv(
        OAUTH_TRANSPORT_ENV,
        "disabled",
    ).strip().lower()

    if transport != "simulated":
        raise HTTPException(
            status_code=503,
            detail=(
                "Somente o transporte OAuth simulado "
                "está disponível nesta etapa"
            ),
        )


@lru_cache(maxsize=1)
def _service() -> MarketplaceOAuthService:
    return MarketplaceOAuthService(
        oauth_repository=MarketplaceOAuthRepository(),
        account_repository=MarketplaceConnectorRepository(),
        secret_store=RuntimeSecretStore.from_environment(),
        transport=_simulated_transport,
        allowed_redirect_uris=(
            MarketplaceOAuthService.redirect_uris_from_environment()
        ),
    )


def _handle(error: MarketplaceOAuthError):
    raise HTTPException(
        status_code=error.status_code,
        detail={
            "code": error.code,
            "message": str(error),
        },
    ) from error


@router.post("/mercado-livre/start")
def start_authorization(
    payload: MarketplaceOAuthStartRequest,
):
    _require_simulated_oauth_enabled()

    try:
        return {
            "status": "success",
            "data": _service().start_authorization(
                redirect_uri=payload.redirect_uri,
                display_name=payload.display_name,
                account_id=payload.account_id,
            ),
        }

    except MarketplaceOAuthError as error:
        _handle(error)


@router.get("/mercado-livre/callback")
def complete_callback(
    code: str = Query(
        min_length=1,
        max_length=2048,
    ),
    state: str = Query(
        min_length=1,
        max_length=2048,
    ),
    redirect_uri: str = Query(
        min_length=8,
        max_length=2048,
    ),
):
    _require_simulated_oauth_enabled()

    try:
        return {
            "status": "success",
            "data": _service().complete_callback(
                code=code,
                state=state,
                redirect_uri=redirect_uri,
            ),
        }

    except MarketplaceOAuthError as error:
        _handle(error)


@router.get("/accounts/{account_id}/status")
def oauth_status(account_id: str):
    _require_simulated_oauth_enabled()

    try:
        return {
            "status": "success",
            "data": _service().status(account_id),
        }

    except MarketplaceOAuthError as error:
        _handle(error)


@router.post("/accounts/{account_id}/refresh")
def refresh_oauth(
    account_id: str,
    payload: MarketplaceOAuthRefreshRequest,
):
    _require_simulated_oauth_enabled()

    try:
        return {
            "status": "success",
            "data": _service().refresh(
                account_id,
                expected_version=payload.expected_version,
            ),
        }

    except MarketplaceOAuthError as error:
        _handle(error)


@router.post("/accounts/{account_id}/disconnect")
def disconnect_oauth(
    account_id: str,
    payload: MarketplaceOAuthDisconnectRequest,
):
    _require_simulated_oauth_enabled()

    try:
        return {
            "status": "success",
            "data": _service().disconnect(
                account_id,
                expected_version=payload.expected_version,
            ),
        }

    except MarketplaceOAuthError as error:
        _handle(error)


@router.post(
    "/sessions/{oauth_session_id}/cancel",
)
def cancel_oauth_session(
    oauth_session_id: str,
):
    _require_simulated_oauth_enabled()

    try:
        return {
            "status": "success",
            "data": _service().cancel_session(
                oauth_session_id,
            ),
        }

    except MarketplaceOAuthError as error:
        _handle(error)
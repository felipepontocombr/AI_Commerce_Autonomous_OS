from __future__ import annotations

from typing import Any

from pydantic import BaseModel
from pydantic import Field


class MarketplaceOAuthStartRequest(BaseModel):
    redirect_uri: str = Field(min_length=8, max_length=2048)
    display_name: str | None = Field(
        default=None,
        min_length=1,
        max_length=256,
    )
    account_id: str | None = Field(
        default=None,
        min_length=1,
        max_length=128,
    )


class MarketplaceOAuthRefreshRequest(BaseModel):
    expected_version: int = Field(ge=1)


class MarketplaceOAuthDisconnectRequest(BaseModel):
    expected_version: int = Field(ge=1)


class MarketplaceOAuthSimulateCodeRequest(BaseModel):
    """
    Payload exclusivo para homologação do transporte OAuth simulado.

    Não representa o fluxo real do Mercado Livre.
    Serve apenas para registrar um authorization code
    no transporte simulado carregado pelo backend.
    """

    code: str = Field(
        min_length=1,
        max_length=2048,
    )

    code_verifier: str = Field(
        min_length=43,
        max_length=128,
    )

    redirect_uri: str = Field(
        min_length=8,
        max_length=2048,
    )

    token_bundle: dict[str, Any]

    identity: dict[str, Any]
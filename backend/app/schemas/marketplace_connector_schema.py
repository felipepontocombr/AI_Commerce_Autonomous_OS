from __future__ import annotations

from datetime import datetime
from typing import Any
from typing import Literal

from pydantic import BaseModel
from pydantic import Field
from pydantic import model_validator


FORBIDDEN_SECRET_KEYS = {
    "access_token",
    "refresh_token",
    "token",
    "password",
    "secret",
    "client_secret",
    "api_key",
    "private_key",
}


def _find_secret_key(value: Any, path: str = "settings") -> str | None:
    if isinstance(value, dict):
        for key, child in value.items():
            normalized = str(key).strip().lower()
            if normalized in FORBIDDEN_SECRET_KEYS:
                return f"{path}.{key}"
            found = _find_secret_key(child, f"{path}.{key}")
            if found:
                return found
    elif isinstance(value, list):
        for index, child in enumerate(value):
            found = _find_secret_key(child, f"{path}[{index}]")
            if found:
                return found
    return None


class ConnectorSecurityMixin(BaseModel):
    @model_validator(mode="after")
    def validate_secret_handling(self):
        settings = getattr(self, "settings", None)
        if settings is not None:
            forbidden_path = _find_secret_key(settings)
            if forbidden_path:
                raise ValueError(
                    "Credenciais brutas não podem ser armazenadas em settings: "
                    f"{forbidden_path}. Use credential_reference."
                )

        connector_type = getattr(self, "connector_type", None)
        credential_reference = getattr(self, "credential_reference", None)
        if connector_type == "api":
            if not credential_reference:
                raise ValueError(
                    "connector_type=api exige credential_reference"
                )
            if not str(credential_reference).startswith(
                ("env://", "vault://", "secret://")
            ):
                raise ValueError(
                    "credential_reference deve usar env://, vault:// ou secret://"
                )
        return self


class MarketplaceConnectorAccountCreate(ConnectorSecurityMixin):
    marketplace: str = Field(min_length=1, max_length=128)
    display_name: str = Field(min_length=1, max_length=256)
    external_account_id: str | None = Field(default=None, max_length=256)
    connector_type: Literal["mock", "api"] = "mock"
    credential_reference: str | None = Field(default=None, max_length=1024)
    settings: dict[str, Any] = Field(default_factory=dict)
    sync_enabled: bool = True
    sync_interval_minutes: int = Field(default=60, ge=1, le=10080)
    rate_limit_requests: int = Field(default=60, ge=1, le=100000)
    rate_limit_window_seconds: int = Field(default=60, ge=1, le=86400)
    next_sync_at: datetime | None = None


class MarketplaceConnectorAccountUpdate(ConnectorSecurityMixin):
    display_name: str | None = Field(default=None, min_length=1, max_length=256)
    external_account_id: str | None = Field(default=None, max_length=256)
    connector_type: Literal["mock", "api"] | None = None
    credential_reference: str | None = Field(default=None, max_length=1024)
    settings: dict[str, Any] | None = None
    status: Literal["ACTIVE", "DISABLED", "ERROR"] | None = None
    sync_enabled: bool | None = None
    sync_interval_minutes: int | None = Field(default=None, ge=1, le=10080)
    rate_limit_requests: int | None = Field(default=None, ge=1, le=100000)
    rate_limit_window_seconds: int | None = Field(
        default=None, ge=1, le=86400
    )
    next_sync_at: datetime | None = None


class MarketplaceSyncRequest(BaseModel):
    dry_run: bool = False
    limit: int = Field(default=100, ge=1, le=500)
    trigger_source: Literal["manual", "scheduler", "recovery"] = "manual"


class MarketplaceSyncDueRequest(BaseModel):
    dry_run: bool = False
    limit_per_account: int = Field(default=100, ge=1, le=500)
    max_accounts: int = Field(default=50, ge=1, le=500)

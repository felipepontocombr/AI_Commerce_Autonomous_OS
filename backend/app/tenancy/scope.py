from __future__ import annotations

from contextvars import ContextVar, Token
import os

from sqlalchemy import event
from sqlalchemy.orm import Session, with_loader_criteria

from app.tenancy.mixin import TenantOwnedMixin


TENANT_ISOLATION_ENV = "SAAS_TENANT_ISOLATION_ENABLED"
TENANT_SCOPE_REVISION = "0008_tenant_scope_columns"

_current_organization_id: ContextVar[str | None] = ContextVar(
    "ai_commerce_current_organization_id",
    default=None,
)
_current_tenant_role: ContextVar[str | None] = ContextVar(
    "ai_commerce_current_tenant_role",
    default=None,
)


class TenantIsolationViolation(RuntimeError):
    pass


def tenant_isolation_enabled() -> bool:
    return os.getenv(TENANT_ISOLATION_ENV, "false").strip().lower() in {
        "1",
        "true",
        "yes",
        "on",
    }


def current_organization_id() -> str | None:
    return _current_organization_id.get()


def current_tenant_role() -> str | None:
    return _current_tenant_role.get()


def bind_tenant_role(role: str | None) -> Token:
    normalized = str(role or "").strip().upper() or None
    return _current_tenant_role.set(normalized)


def reset_tenant_role(token: Token) -> None:
    _current_tenant_role.reset(token)


def activate_tenant_scope(organization_id: str) -> Token:
    normalized = str(organization_id or "").strip()
    if not normalized:
        raise TenantIsolationViolation("organization_id obrigatório para isolamento tenant.")
    return _current_organization_id.set(normalized)


def reset_tenant_scope(token: Token) -> None:
    _current_organization_id.reset(token)


@event.listens_for(Session, "do_orm_execute")
def _apply_tenant_filter(execute_state):
    organization_id = current_organization_id()
    if not organization_id or not execute_state.is_select:
        return

    execute_state.statement = execute_state.statement.options(
        with_loader_criteria(
            TenantOwnedMixin,
            lambda model: model.organization_id == organization_id,
            include_aliases=True,
        )
    )


@event.listens_for(Session, "before_flush")
def _guard_tenant_writes(session, _flush_context, _instances):
    organization_id = current_organization_id()

    for record in session.new:
        if not isinstance(record, TenantOwnedMixin):
            continue
        record_organization = getattr(record, "organization_id", None)
        if organization_id:
            if record_organization not in {None, organization_id}:
                raise TenantIsolationViolation(
                    "Tentativa de criar registro para organização diferente do contexto autenticado."
                )
            if record_organization is None:
                record.organization_id = organization_id
        elif tenant_isolation_enabled() and record_organization is None:
            raise TenantIsolationViolation(
                "Escrita tenant sem organization_id explícito foi bloqueada."
            )

    if not organization_id:
        return

    for record in session.dirty:
        if not isinstance(record, TenantOwnedMixin):
            continue
        record_organization = getattr(record, "organization_id", None)
        if record_organization not in {None, organization_id}:
            raise TenantIsolationViolation(
                "Tentativa de alterar registro de outra organização foi bloqueada."
            )

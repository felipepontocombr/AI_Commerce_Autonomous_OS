from __future__ import annotations

import os

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.services.auth_service import AuthService, identity_enabled
from app.tenancy.context import TenantContext
from app.tenancy.scope import (
    TENANT_SCOPE_REVISION,
    activate_tenant_scope,
    bind_tenant_role,
    reset_tenant_scope,
    reset_tenant_role,
    tenant_isolation_enabled,
)


bearer = HTTPBearer(auto_error=False)


def _auth_service():
    return AuthService()


def tenant_request_scope(
    credentials: HTTPAuthorizationCredentials = Depends(bearer),
    service: AuthService = Depends(_auth_service),
):
    """Authenticate and bind organization context when tenant isolation is enabled.

    With the feature flag off this is a no-op, preserving the pre-SaaS behavior.
    """

    if not tenant_isolation_enabled():
        yield None
        return

    if not identity_enabled():
        raise HTTPException(
            status_code=503,
            detail="Tenant isolation requires SAAS_IDENTITY_ENABLED=true.",
        )

    configured_target = os.getenv(
        "AI_COMMERCE_MIGRATION_TARGET",
        "0006_marketplace_oauth",
    ).strip()
    if configured_target not in {TENANT_SCOPE_REVISION, "0009_invitations_org_switching"}:
        raise HTTPException(
            status_code=503,
            detail=(
                "Tenant isolation is disabled until migration "
                f"{TENANT_SCOPE_REVISION} is explicitly selected and homologated."
            ),
        )

    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=401,
            detail="Token Bearer obrigatório para recurso tenant.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        identity = service.authenticate_access(credentials.credentials)
    except Exception as error:
        raise HTTPException(
            status_code=401,
            detail="Token de acesso inválido ou sessão indisponível.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from error

    context = TenantContext.from_identity(identity)
    token = activate_tenant_scope(context.organization_id)
    role_token = bind_tenant_role(context.role)
    try:
        yield context
    finally:
        reset_tenant_role(role_token)
        reset_tenant_scope(token)

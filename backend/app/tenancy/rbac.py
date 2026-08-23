from __future__ import annotations

from dataclasses import dataclass

from fastapi import HTTPException

from app.tenancy.scope import current_tenant_role, tenant_isolation_enabled


class Permission:
    ORG_READ = "org.read"
    MEMBERS_READ = "org.members.read"
    MEMBERS_MANAGE = "org.members.manage"
    INVITATIONS_MANAGE = "org.invitations.manage"
    PRODUCTS_READ = "products.read"
    PRODUCTS_WRITE = "products.write"
    MARKETPLACE_READ = "marketplace.read"
    MARKETPLACE_MANAGE = "marketplace.manage"
    MARKETPLACE_SYNC = "marketplace.sync"
    PUBLICATION_READ = "publication.read"
    PUBLICATION_MANAGE = "publication.manage"
    AGENTS_EXECUTE = "agents.execute"
    UGC_GENERATE = "ugc.generate"
    SCHEDULER_MANAGE = "scheduler.manage"


ROLE_PERMISSIONS = {
    "OWNER": {
        Permission.ORG_READ,
        Permission.MEMBERS_READ,
        Permission.MEMBERS_MANAGE,
        Permission.INVITATIONS_MANAGE,
        Permission.PRODUCTS_READ,
        Permission.PRODUCTS_WRITE,
        Permission.MARKETPLACE_READ,
        Permission.MARKETPLACE_MANAGE,
        Permission.MARKETPLACE_SYNC,
        Permission.PUBLICATION_READ,
        Permission.PUBLICATION_MANAGE,
        Permission.AGENTS_EXECUTE,
        Permission.UGC_GENERATE,
        Permission.SCHEDULER_MANAGE,
    },
    "ADMIN": {
        Permission.ORG_READ,
        Permission.MEMBERS_READ,
        Permission.INVITATIONS_MANAGE,
        Permission.PRODUCTS_READ,
        Permission.PRODUCTS_WRITE,
        Permission.MARKETPLACE_READ,
        Permission.MARKETPLACE_MANAGE,
        Permission.MARKETPLACE_SYNC,
        Permission.PUBLICATION_READ,
        Permission.PUBLICATION_MANAGE,
        Permission.AGENTS_EXECUTE,
        Permission.UGC_GENERATE,
        Permission.SCHEDULER_MANAGE,
    },
    "MEMBER": {
        Permission.ORG_READ,
        Permission.PRODUCTS_READ,
        Permission.MARKETPLACE_READ,
        Permission.PUBLICATION_READ,
        Permission.AGENTS_EXECUTE,
        Permission.UGC_GENERATE,
    },
}


def role_has_permission(role: str | None, permission: str) -> bool:
    normalized = str(role or "").strip().upper()
    return permission in ROLE_PERMISSIONS.get(normalized, set())


def assert_role_permission(role: str | None, permission: str) -> None:
    if not role_has_permission(role, permission):
        raise HTTPException(
            status_code=403,
            detail=f"Permissão insuficiente para {permission}.",
        )


def enforce_current_permission(permission: str) -> None:
    """Enforce RBAC only when tenant isolation is enabled.

    This preserves the pre-SaaS/homologated behavior while feature flags remain
    disabled. Once tenant isolation is enabled, router-level tenant_request_scope
    binds the authenticated role for the duration of the request.
    """

    if not tenant_isolation_enabled():
        return
    assert_role_permission(current_tenant_role(), permission)

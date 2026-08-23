import os

from sqlalchemy import Column, ForeignKey, String
from sqlalchemy.orm import declared_attr


TENANT_SCOPE_REVISION = "0008_tenant_scope_columns"
TENANT_SCOPE_COMPATIBLE_REVISIONS = {TENANT_SCOPE_REVISION, "0009_invitations_org_switching"}


def tenant_column_mapping_enabled() -> bool:
    """Map tenant columns only when the 0008 runtime is explicitly selected.

    This preserves binary compatibility with the still-homologated 0006/0007
    schemas after files are replaced but before the additive 0008 migration is
    approved and applied. A process restart is required when enabling 0008.
    """

    target = os.getenv("AI_COMMERCE_MIGRATION_TARGET", "0006_marketplace_oauth").strip()
    isolation = os.getenv("SAAS_TENANT_ISOLATION_ENABLED", "false").strip().lower() in {
        "1",
        "true",
        "yes",
        "on",
    }
    return target in TENANT_SCOPE_COMPATIBLE_REVISIONS or isolation


class TenantOwnedMixin:
    """Marks business rows that belong to one SaaS organization."""

    @declared_attr
    def organization_id(cls):
        if not tenant_column_mapping_enabled():
            return None
        return Column(
            String(128),
            ForeignKey("organizations.organization_id"),
            nullable=True,
            index=True,
        )

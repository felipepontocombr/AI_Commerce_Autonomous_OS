from __future__ import annotations

import os

from sqlalchemy import inspect
from sqlalchemy import text

from app.database.connection import engine


class OnboardingService:
    """Read-only onboarding readiness snapshot for one organization."""

    def __init__(self, bind_engine=None):
        self.engine = bind_engine or engine

    @staticmethod
    def _bool_env(name: str, default: bool = False) -> bool:
        raw = os.getenv(name)
        if raw is None:
            return default
        return raw.strip().lower() in {"1", "true", "yes", "on"}

    def snapshot(self, organization_id: str) -> dict:
        with self.engine.connect() as connection:
            inspector = inspect(connection)
            tables = set(inspector.get_table_names())

            active_members = 0
            if "organization_members" in tables:
                active_members = int(
                    connection.execute(
                        text(
                            "SELECT COUNT(*) FROM organization_members "
                            "WHERE organization_id=:organization_id AND status='ACTIVE'"
                        ),
                        {"organization_id": organization_id},
                    ).scalar_one()
                )

            tenant_schema_ready = False
            product_count = 0
            marketplace_account_count = 0
            if "products" in tables and "marketplace_connector_accounts" in tables:
                product_columns = {c["name"] for c in inspector.get_columns("products")}
                marketplace_columns = {
                    c["name"]
                    for c in inspector.get_columns("marketplace_connector_accounts")
                }
                tenant_schema_ready = (
                    "organization_id" in product_columns
                    and "organization_id" in marketplace_columns
                )
                if tenant_schema_ready:
                    product_count = int(
                        connection.execute(
                            text(
                                "SELECT COUNT(*) FROM products "
                                "WHERE organization_id=:organization_id"
                            ),
                            {"organization_id": organization_id},
                        ).scalar_one()
                    )
                    marketplace_account_count = int(
                        connection.execute(
                            text(
                                "SELECT COUNT(*) FROM marketplace_connector_accounts "
                                "WHERE organization_id=:organization_id"
                            ),
                            {"organization_id": organization_id},
                        ).scalar_one()
                    )

        steps = [
            {
                "key": "account",
                "status": "COMPLETE",
                "required": True,
                "label": "Conta criada",
            },
            {
                "key": "organization",
                "status": "COMPLETE",
                "required": True,
                "label": "Organização ativa",
            },
            {
                "key": "marketplace",
                "status": (
                    "BLOCKED_BY_MIGRATION"
                    if not tenant_schema_ready
                    else ("COMPLETE" if marketplace_account_count > 0 else "PENDING")
                ),
                "required": True,
                "label": "Conectar primeiro marketplace",
            },
            {
                "key": "product",
                "status": (
                    "BLOCKED_BY_MIGRATION"
                    if not tenant_schema_ready
                    else ("COMPLETE" if product_count > 0 else "PENDING")
                ),
                "required": True,
                "label": "Preparar primeiro produto",
            },
            {
                "key": "team",
                "status": "COMPLETE" if active_members > 1 else "OPTIONAL",
                "required": False,
                "label": "Convidar equipe",
            },
        ]

        if not tenant_schema_ready:
            next_action = "homologate_tenant_migration_0008"
        elif marketplace_account_count == 0:
            next_action = "connect_marketplace"
        elif product_count == 0:
            next_action = "prepare_first_product"
        else:
            next_action = "run_first_workflow"

        return {
            "organization_id": organization_id,
            "tenant_schema_ready": tenant_schema_ready,
            "active_members": active_members,
            "marketplace_accounts": marketplace_account_count,
            "products": product_count,
            "ugc_automation_enabled": self._bool_env(
                "UGC_VIDEO_AUTOMATION_ENABLED", False
            ),
            "ready_for_first_value": (
                tenant_schema_ready
                and marketplace_account_count > 0
                and product_count > 0
            ),
            "next_action": next_action,
            "steps": steps,
        }

from __future__ import annotations

import os

from sqlalchemy import inspect, text

from app.database.connection import engine as default_engine
from app.database.migration_runner import TENANT_SCOPE_REVISION


TENANT_TABLES = (
    "products",
    "workflow_execution_history",
    "ai_decision_history",
    "publication_queue",
    "publication_execution_history",
    "creative_performance_history",
    "performance_ingestion_history",
    "performance_event_registry",
    "marketplace_connector_accounts",
    "marketplace_sync_cursors",
    "marketplace_sync_runs",
    "marketplace_sync_dead_letters",
    "marketplace_oauth_sessions",
    "marketplace_listing_mappings",
)


class TenantBackfillError(RuntimeError):
    pass


class TenantBackfillDisabled(TenantBackfillError):
    pass


class TenantBackfillService:
    def __init__(self, engine=None):
        self.engine = engine or default_engine

    @staticmethod
    def enabled() -> bool:
        return os.getenv("SAAS_TENANT_BACKFILL_ENABLED", "false").strip().lower() in {
            "1",
            "true",
            "yes",
            "on",
        }

    def _validate_schema(self, connection, organization_id: str) -> None:
        inspector = inspect(connection)
        tables = set(inspector.get_table_names())
        required = {"organizations", "alembic_version", *TENANT_TABLES}
        missing = sorted(required - tables)
        if missing:
            raise TenantBackfillError(
                "Schema incompleto para backfill tenant: " + ", ".join(missing)
            )
        revision = connection.execute(
            text("SELECT version_num FROM alembic_version")
        ).scalar_one_or_none()
        if revision != TENANT_SCOPE_REVISION:
            raise TenantBackfillError(
                f"Backfill exige migration {TENANT_SCOPE_REVISION}; atual={revision}."
            )
        exists = connection.execute(
            text(
                "SELECT 1 FROM organizations WHERE organization_id = :organization_id"
            ),
            {"organization_id": organization_id},
        ).scalar_one_or_none()
        if not exists:
            raise TenantBackfillError("organization_id informado não existe.")
        for table_name in TENANT_TABLES:
            columns = {c["name"] for c in inspector.get_columns(table_name)}
            if "organization_id" not in columns:
                raise TenantBackfillError(
                    f"Tabela {table_name} ainda não possui organization_id."
                )

    def plan(self, organization_id: str) -> dict:
        organization_id = str(organization_id or "").strip()
        if not organization_id:
            raise TenantBackfillError("organization_id obrigatório.")
        with self.engine.connect() as connection:
            self._validate_schema(connection, organization_id)
            tables = []
            total_unowned = 0
            other_organizations = set()
            for table_name in TENANT_TABLES:
                total = int(
                    connection.execute(text(f'SELECT COUNT(*) FROM "{table_name}"')).scalar_one()
                )
                unowned = int(
                    connection.execute(
                        text(
                            f'SELECT COUNT(*) FROM "{table_name}" '
                            'WHERE organization_id IS NULL'
                        )
                    ).scalar_one()
                )
                owned_target = int(
                    connection.execute(
                        text(
                            f'SELECT COUNT(*) FROM "{table_name}" '
                            'WHERE organization_id = :organization_id'
                        ),
                        {"organization_id": organization_id},
                    ).scalar_one()
                )
                others = {
                    str(row[0])
                    for row in connection.execute(
                        text(
                            f'SELECT DISTINCT organization_id FROM "{table_name}" '
                            'WHERE organization_id IS NOT NULL '
                            'AND organization_id <> :organization_id'
                        ),
                        {"organization_id": organization_id},
                    ).all()
                }
                other_organizations.update(others)
                total_unowned += unowned
                tables.append(
                    {
                        "table": table_name,
                        "total_rows": total,
                        "unowned_rows": unowned,
                        "owned_by_target": owned_target,
                        "other_organizations": sorted(others),
                    }
                )
            return {
                "mode": "dry_run",
                "organization_id": organization_id,
                "revision": TENANT_SCOPE_REVISION,
                "total_unowned_rows": total_unowned,
                "existing_other_organizations": sorted(other_organizations),
                "tables": tables,
                "confirmation_required": f"BACKFILL_LEGACY_TO:{organization_id}",
            }

    def apply(
        self,
        organization_id: str,
        *,
        confirmation: str,
        allow_existing_other_tenants: bool = False,
    ) -> dict:
        if not self.enabled():
            raise TenantBackfillDisabled(
                "Backfill bloqueado. Defina SAAS_TENANT_BACKFILL_ENABLED=true somente durante homologação controlada."
            )
        plan = self.plan(organization_id)
        expected = plan["confirmation_required"]
        if confirmation != expected:
            raise TenantBackfillError(
                "Confirmação inválida. Nenhum registro foi alterado."
            )
        if plan["existing_other_organizations"] and not allow_existing_other_tenants:
            raise TenantBackfillError(
                "Existem registros já pertencentes a outras organizações. "
                "Revise o plano antes de permitir ambiente misto."
            )

        changed = {}
        with self.engine.begin() as connection:
            self._validate_schema(connection, organization_id)
            for table_name in TENANT_TABLES:
                result = connection.execute(
                    text(
                        f'UPDATE "{table_name}" SET organization_id = :organization_id '
                        'WHERE organization_id IS NULL'
                    ),
                    {"organization_id": organization_id},
                )
                changed[table_name] = max(int(result.rowcount or 0), 0)

        after = self.plan(organization_id)
        if after["total_unowned_rows"] != 0:
            raise TenantBackfillError(
                "Backfill terminou com registros sem organização; interrompa ativação do isolamento."
            )
        return {
            "mode": "applied",
            "organization_id": organization_id,
            "changed_rows": changed,
            "total_changed_rows": sum(changed.values()),
            "remaining_unowned_rows": after["total_unowned_rows"],
        }

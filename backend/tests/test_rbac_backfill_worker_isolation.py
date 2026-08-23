import os
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")

from fastapi import HTTPException
from sqlalchemy import create_engine, text

from app.database.migration_runner import TENANT_SCOPE_REVISION, run_database_migrations
from app.services.auth_service import AuthService
from app.services.marketplace_connector_service import MarketplaceSyncService
from app.services.tenant_backfill_service import (
    TenantBackfillDisabled,
    TenantBackfillError,
    TenantBackfillService,
)
from app.tenancy.rbac import Permission, assert_role_permission, role_has_permission
from app.tenancy.scope import (
    bind_tenant_role,
    current_organization_id,
    current_tenant_role,
    reset_tenant_role,
)


class FakeIdentityRepository:
    def __init__(self, member, owner_count=1):
        self.member = dict(member)
        self.owner_count = owner_count

    def schema_ready(self):
        return True

    def get_member(self, organization_id, member_id):
        if organization_id == self.member["organization_id"] and member_id == self.member["member_id"]:
            return dict(self.member)
        return None

    def count_active_owners(self, organization_id):
        return self.owner_count

    def update_member(self, organization_id, member_id, *, role=None, status=None, now=None):
        if self.get_member(organization_id, member_id) is None:
            return None
        if role is not None:
            self.member["role"] = role
        if status is not None:
            self.member["status"] = status
        return dict(self.member)


class FakeConnectorRepository:
    def __init__(self):
        self.accounts = [
            {"account_id": "a1", "organization_id": "org_a"},
            {"account_id": "a2", "organization_id": "org_b"},
            {"account_id": "legacy", "organization_id": None},
        ]
        self.dead_letters = [
            {"dead_letter_id": "d1", "organization_id": "org_a"},
            {"dead_letter_id": "legacy-dl", "organization_id": None},
        ]

    def list_due_accounts(self, limit=50):
        return self.accounts[:limit]

    def due_dead_letters(self, limit=100):
        return self.dead_letters[:limit]


class RecordingSyncService(MarketplaceSyncService):
    def __init__(self):
        self.repository = FakeConnectorRepository()
        self.ingestion_service = object()
        self.registry = object()
        self.account_contexts = []
        self.dead_letter_contexts = []

    def sync_account(self, account_id, dry_run=False, limit=100, trigger_source="manual"):
        self.account_contexts.append((account_id, current_organization_id()))
        return {"account_id": account_id, "organization_id": current_organization_id()}

    def retry_dead_letter(self, dead_letter_id):
        self.dead_letter_contexts.append((dead_letter_id, current_organization_id()))
        return {"dead_letter_id": dead_letter_id, "organization_id": current_organization_id()}


class RBACBackfillWorkerIsolationTests(unittest.TestCase):
    def setUp(self):
        self.old_env = dict(os.environ)

    def tearDown(self):
        os.environ.clear()
        os.environ.update(self.old_env)

    def test_role_matrix_separates_member_from_management_actions(self):
        self.assertTrue(role_has_permission("MEMBER", Permission.PRODUCTS_READ))
        self.assertTrue(role_has_permission("MEMBER", Permission.AGENTS_EXECUTE))
        self.assertFalse(role_has_permission("MEMBER", Permission.PRODUCTS_WRITE))
        self.assertFalse(role_has_permission("MEMBER", Permission.MARKETPLACE_MANAGE))
        self.assertTrue(role_has_permission("ADMIN", Permission.PUBLICATION_MANAGE))
        self.assertFalse(role_has_permission("ADMIN", Permission.MEMBERS_MANAGE))
        self.assertTrue(role_has_permission("OWNER", Permission.MEMBERS_MANAGE))

    def test_rbac_denial_is_http_403(self):
        with self.assertRaises(HTTPException) as raised:
            assert_role_permission("MEMBER", Permission.PUBLICATION_MANAGE)
        self.assertEqual(raised.exception.status_code, 403)

    def test_role_context_can_be_bound_and_reset_for_request_rbac(self):
        token = bind_tenant_role("admin")
        try:
            self.assertEqual(current_tenant_role(), "ADMIN")
        finally:
            reset_tenant_role(token)
        self.assertIsNone(current_tenant_role())

    def test_cannot_demote_last_active_owner(self):
        os.environ["SAAS_IDENTITY_ENABLED"] = "true"
        os.environ["AI_COMMERCE_AUTH_JWT_SECRET"] = "x" * 48
        repo = FakeIdentityRepository(
            {
                "member_id": "m1",
                "organization_id": "org_a",
                "user_id": "u1",
                "role": "OWNER",
                "status": "ACTIVE",
            },
            owner_count=1,
        )
        service = AuthService(repository=repo)
        with self.assertRaises(ValueError):
            service.update_current_member(
                organization_id="org_a",
                member_id="m1",
                role="ADMIN",
            )

    def test_owner_can_demote_owner_when_another_active_owner_exists(self):
        os.environ["SAAS_IDENTITY_ENABLED"] = "true"
        os.environ["AI_COMMERCE_AUTH_JWT_SECRET"] = "x" * 48
        repo = FakeIdentityRepository(
            {
                "member_id": "m1",
                "organization_id": "org_a",
                "user_id": "u1",
                "role": "OWNER",
                "status": "ACTIVE",
            },
            owner_count=2,
        )
        service = AuthService(repository=repo)
        updated = service.update_current_member(
            organization_id="org_a",
            member_id="m1",
            role="ADMIN",
        )
        self.assertEqual(updated["role"], "ADMIN")

    def _backfill_db(self):
        tmp = tempfile.TemporaryDirectory()
        engine = create_engine(f"sqlite:///{Path(tmp.name) / 'backfill.db'}")
        run_database_migrations(engine, target_revision=TENANT_SCOPE_REVISION)
        with engine.begin() as connection:
            connection.execute(
                text(
                    "INSERT INTO organizations (organization_id,name,slug,status) "
                    "VALUES ('org_legacy','Legacy','legacy','ACTIVE')"
                )
            )
            connection.execute(
                text(
                    "INSERT INTO products "
                    "(sku,name,category,brand,cost,price,stock,margin,ai_status,status,version) "
                    "VALUES ('LEGACY-1','Legacy','cat','Marca',10,20,1,50,'analyzed','active',1)"
                )
            )
        return tmp, engine

    def test_backfill_plan_is_read_only_and_reports_legacy_rows(self):
        tmp, engine = self._backfill_db()
        try:
            service = TenantBackfillService(engine=engine)
            plan = service.plan("org_legacy")
            self.assertEqual(plan["mode"], "dry_run")
            self.assertGreaterEqual(plan["total_unowned_rows"], 1)
            with engine.connect() as connection:
                value = connection.execute(
                    text("SELECT organization_id FROM products WHERE sku='LEGACY-1'")
                ).scalar_one()
            self.assertIsNone(value)
        finally:
            engine.dispose()
            tmp.cleanup()

    def test_backfill_apply_requires_feature_flag_and_exact_confirmation(self):
        tmp, engine = self._backfill_db()
        try:
            service = TenantBackfillService(engine=engine)
            with self.assertRaises(TenantBackfillDisabled):
                service.apply("org_legacy", confirmation="BACKFILL_LEGACY_TO:org_legacy")
            os.environ["SAAS_TENANT_BACKFILL_ENABLED"] = "true"
            with self.assertRaises(TenantBackfillError):
                service.apply("org_legacy", confirmation="wrong")
        finally:
            engine.dispose()
            tmp.cleanup()

    def test_backfill_apply_assigns_only_null_rows_transactionally(self):
        tmp, engine = self._backfill_db()
        try:
            os.environ["SAAS_TENANT_BACKFILL_ENABLED"] = "true"
            service = TenantBackfillService(engine=engine)
            result = service.apply(
                "org_legacy",
                confirmation="BACKFILL_LEGACY_TO:org_legacy",
            )
            self.assertEqual(result["remaining_unowned_rows"], 0)
            with engine.connect() as connection:
                value = connection.execute(
                    text("SELECT organization_id FROM products WHERE sku='LEGACY-1'")
                ).scalar_one()
            self.assertEqual(value, "org_legacy")
        finally:
            engine.dispose()
            tmp.cleanup()

    def test_connector_worker_cycles_each_owned_account_inside_its_tenant(self):
        os.environ["SAAS_TENANT_ISOLATION_ENABLED"] = "true"
        service = RecordingSyncService()
        result = service.sync_due(max_accounts=10)
        self.assertEqual(
            service.account_contexts,
            [("a1", "org_a"), ("a2", "org_b")],
        )
        self.assertEqual(service.dead_letter_contexts, [("d1", "org_a")])
        self.assertEqual(result["skipped_unowned_accounts"], ["legacy"])
        self.assertEqual(
            result["dead_letter_retries"]["skipped_unowned"],
            ["legacy-dl"],
        )
        self.assertIsNone(current_organization_id())

    def test_connector_worker_is_opt_in_in_compose(self):
        compose = (Path(__file__).resolve().parents[2] / "docker-compose.yml").read_text()
        self.assertIn('profiles: ["connectors"]', compose)
        self.assertIn("MARKETPLACE_CONNECTOR_WORKER_ENABLED", compose)
        self.assertIn("${MARKETPLACE_CONNECTOR_WORKER_ENABLED:-false}", compose)


if __name__ == "__main__":
    unittest.main()

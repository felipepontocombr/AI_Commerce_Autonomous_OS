import os
import tempfile
from pathlib import Path
import unittest

os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")

from sqlalchemy import create_engine
from sqlalchemy import inspect
from sqlalchemy import text
from sqlalchemy.orm import sessionmaker

from app.api.auth import router as auth_router
from app.database.migration_runner import INVITATIONS_SWITCHING_REVISION
from app.database.migration_runner import LIVE_CONNECTOR_SECURITY_REVISION
from app.database.migration_runner import run_database_migrations
from app.repositories.identity_repository import IdentityRepository
from app.services.auth_service import AuthService
from app.services.auth_service import CollaborationSchemaUnavailable
from app.services.auth_service import InvalidInvitationError
from app.services.onboarding_service import OnboardingService
from app.tenancy.mixin import tenant_column_mapping_enabled
from app.tenancy.rbac import Permission
from app.tenancy.rbac import role_has_permission


class InvitationsOnboardingOrgSwitchingTests(unittest.TestCase):
    def setUp(self):
        self.old_env = dict(os.environ)
        os.environ["SAAS_IDENTITY_ENABLED"] = "true"
        os.environ["AI_COMMERCE_AUTH_JWT_SECRET"] = "z" * 48
        os.environ["AI_COMMERCE_MIGRATION_TARGET"] = INVITATIONS_SWITCHING_REVISION
        os.environ["SAAS_INVITATION_MANUAL_DELIVERY_ENABLED"] = "true"
        self.tmp = tempfile.TemporaryDirectory()
        self.engine = create_engine(f"sqlite:///{Path(self.tmp.name) / 'saas.db'}")
        run_database_migrations(
            self.engine,
            target_revision=INVITATIONS_SWITCHING_REVISION,
        )
        self.session_factory = sessionmaker(bind=self.engine)
        self.repository = IdentityRepository(session_factory=self.session_factory)
        self.service = AuthService(repository=self.repository)

    def tearDown(self):
        self.engine.dispose()
        self.tmp.cleanup()
        os.environ.clear()
        os.environ.update(self.old_env)

    def _register(self, email, org):
        return self.service.register(
            email=email,
            password="SenhaSegura123!",
            full_name=email.split("@")[0].title(),
            organization_name=org,
        )

    def test_0009_is_explicit_and_strictly_additive(self):
        tables = set(inspect(self.engine).get_table_names())
        self.assertIn("organization_invitations", tables)
        self.assertIn("session_organization_contexts", tables)
        self.assertIn("marketplace_oauth_sessions", tables)
        with self.engine.connect() as connection:
            revision = connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
        self.assertEqual(revision, INVITATIONS_SWITCHING_REVISION)

        result = run_database_migrations(self.engine, target_revision=LIVE_CONNECTOR_SECURITY_REVISION)
        self.assertEqual(result["revision"], INVITATIONS_SWITCHING_REVISION)
        self.assertEqual(result["action"], "database_ahead_of_safe_default")

    def test_invitation_token_is_returned_once_for_manual_delivery_and_only_hash_is_stored(self):
        owner = self._register("owner@example.com", "Loja Owner")
        invitation = self.service.create_invitation(
            organization_id=owner["organization"]["organization_id"],
            invited_by_user_id=owner["user"]["user_id"],
            actor_role="OWNER",
            email="new@example.com",
            role="ADMIN",
        )
        token = invitation["delivery"]["token"]
        self.assertTrue(token)
        with self.engine.connect() as connection:
            stored = connection.execute(
                text("SELECT token_hash FROM organization_invitations WHERE invitation_id=:id"),
                {"id": invitation["invitation_id"]},
            ).scalar_one()
        self.assertNotEqual(stored, token)
        self.assertEqual(len(stored), 64)

    def test_new_user_can_accept_invitation_without_creating_parallel_organization(self):
        owner = self._register("owner@example.com", "Loja Owner")
        invitation = self.service.create_invitation(
            organization_id=owner["organization"]["organization_id"],
            invited_by_user_id=owner["user"]["user_id"],
            actor_role="OWNER",
            email="new@example.com",
            role="ADMIN",
        )
        accepted = self.service.accept_invitation_new_user(
            token=invitation["delivery"]["token"],
            full_name="Nova Admin",
            password="SenhaNova123!",
        )
        self.assertEqual(accepted["role"], "ADMIN")
        self.assertEqual(
            accepted["organization"]["organization_id"],
            owner["organization"]["organization_id"],
        )
        organizations = self.service.list_organizations(accepted["user"]["user_id"])
        self.assertEqual(len(organizations), 1)

    def test_existing_user_accepts_second_org_and_refresh_preserves_switched_org(self):
        first = self._register("multi@example.com", "Primeira Loja")
        second_owner = self._register("owner2@example.com", "Segunda Loja")
        invitation = self.service.create_invitation(
            organization_id=second_owner["organization"]["organization_id"],
            invited_by_user_id=second_owner["user"]["user_id"],
            actor_role="OWNER",
            email="multi@example.com",
            role="MEMBER",
        )
        accepted = self.service.accept_invitation_existing_user(
            token=invitation["delivery"]["token"],
            user_id=first["user"]["user_id"],
            session_id=first["session_id"],
        )
        self.assertEqual(
            accepted["organization"]["organization_id"],
            second_owner["organization"]["organization_id"],
        )
        identity = self.service.authenticate_access(accepted["access_token"])
        self.assertEqual(
            identity["organization"]["organization_id"],
            second_owner["organization"]["organization_id"],
        )
        refreshed = self.service.refresh(accepted["refresh_token"])
        self.assertEqual(
            refreshed["organization"]["organization_id"],
            second_owner["organization"]["organization_id"],
        )

        switched_back = self.service.switch_organization(
            user_id=first["user"]["user_id"],
            session_id=refreshed["session_id"],
            organization_id=first["organization"]["organization_id"],
        )
        refreshed_back = self.service.refresh(switched_back["refresh_token"])
        self.assertEqual(
            refreshed_back["organization"]["organization_id"],
            first["organization"]["organization_id"],
        )
        self.assertEqual(len(self.service.list_organizations(first["user"]["user_id"])), 2)

    def test_admin_can_invite_member_but_not_another_admin(self):
        owner = self._register("owner@example.com", "Loja")
        admin_invite = self.service.create_invitation(
            organization_id=owner["organization"]["organization_id"],
            invited_by_user_id=owner["user"]["user_id"],
            actor_role="OWNER",
            email="admin@example.com",
            role="ADMIN",
        )
        admin = self.service.accept_invitation_new_user(
            token=admin_invite["delivery"]["token"],
            full_name="Admin",
            password="SenhaAdmin123!",
        )
        member_invite = self.service.create_invitation(
            organization_id=owner["organization"]["organization_id"],
            invited_by_user_id=admin["user"]["user_id"],
            actor_role="ADMIN",
            email="member@example.com",
            role="MEMBER",
        )
        self.assertEqual(member_invite["role"], "MEMBER")
        with self.assertRaises(PermissionError):
            self.service.create_invitation(
                organization_id=owner["organization"]["organization_id"],
                invited_by_user_id=admin["user"]["user_id"],
                actor_role="ADMIN",
                email="admin2@example.com",
                role="ADMIN",
            )
        self.assertTrue(role_has_permission("ADMIN", Permission.INVITATIONS_MANAGE))

    def test_revoked_invitation_cannot_be_accepted(self):
        owner = self._register("owner@example.com", "Loja")
        invitation = self.service.create_invitation(
            organization_id=owner["organization"]["organization_id"],
            invited_by_user_id=owner["user"]["user_id"],
            actor_role="OWNER",
            email="revoked@example.com",
            role="MEMBER",
        )
        self.service.revoke_invitation(
            owner["organization"]["organization_id"],
            invitation["invitation_id"],
        )
        with self.assertRaises(InvalidInvitationError):
            self.service.accept_invitation_new_user(
                token=invitation["delivery"]["token"],
                full_name="Revoked",
                password="SenhaRevogada123!",
            )

    def test_onboarding_snapshot_is_read_only_and_truthful(self):
        owner = self._register("owner@example.com", "Loja")
        organization_id = owner["organization"]["organization_id"]
        service = OnboardingService(bind_engine=self.engine)
        snapshot = service.snapshot(organization_id)
        self.assertTrue(snapshot["tenant_schema_ready"])
        self.assertEqual(snapshot["marketplace_accounts"], 0)
        self.assertEqual(snapshot["products"], 0)
        self.assertFalse(snapshot["ready_for_first_value"])
        self.assertEqual(snapshot["next_action"], "connect_marketplace")

    def test_collaboration_endpoints_are_registered(self):
        paths = {route.path for route in auth_router.routes}
        expected = {
            "/organizations",
            "/organizations/switch",
            "/auth/invitations/{token}",
            "/auth/invitations/accept-new-user",
            "/auth/invitations/accept-existing",
            "/organizations/current/invitations",
            "/organizations/current/invitations/{invitation_id}",
            "/onboarding/status",
        }
        self.assertTrue(expected.issubset(paths))

    def test_0009_runtime_keeps_tenant_column_mapping_enabled(self):
        os.environ["AI_COMMERCE_MIGRATION_TARGET"] = INVITATIONS_SWITCHING_REVISION
        os.environ["SAAS_TENANT_ISOLATION_ENABLED"] = "false"
        self.assertTrue(tenant_column_mapping_enabled())

    def test_switching_requires_0009_schema(self):
        temp = tempfile.TemporaryDirectory()
        engine = create_engine(f"sqlite:///{Path(temp.name) / 'old.db'}")
        try:
            run_database_migrations(engine, target_revision="0008_tenant_scope_columns")
            repo = IdentityRepository(session_factory=sessionmaker(bind=engine))
            service = AuthService(repository=repo)
            with self.assertRaises(CollaborationSchemaUnavailable):
                service.switch_organization(
                    user_id="usr_missing",
                    session_id="ses_missing",
                    organization_id="org_missing",
                )
        finally:
            engine.dispose()
            temp.cleanup()


if __name__ == "__main__":
    unittest.main()

import os
import tempfile
from pathlib import Path
import unittest

os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")

from sqlalchemy import create_engine
from sqlalchemy import inspect
from sqlalchemy.orm import sessionmaker

from app.api.auth import router as auth_router
from app.database.migration_runner import IDENTITY_TENANCY_REVISION
from app.database.migration_runner import LIVE_CONNECTOR_SECURITY_REVISION
from app.database.migration_runner import run_database_migrations
from app.models.identity import UserModel
from app.repositories.identity_repository import IdentityConflictError
from app.repositories.identity_repository import IdentityRepository
from app.services.auth_service import AuthService
from app.services.auth_service import IdentityFeatureDisabled
from app.services.auth_service import IdentitySchemaUnavailable
from app.services.auth_service import InvalidCredentialsError
from app.services.auth_service import InvalidSessionError
from app.services.auth_service import hash_refresh_token


class IdentityTenancyTestCase(unittest.TestCase):
    def setUp(self):
        self.previous = {
            "SAAS_IDENTITY_ENABLED": os.environ.get("SAAS_IDENTITY_ENABLED"),
            "AI_COMMERCE_AUTH_JWT_SECRET": os.environ.get("AI_COMMERCE_AUTH_JWT_SECRET"),
            "AI_COMMERCE_MIGRATION_TARGET": os.environ.get("AI_COMMERCE_MIGRATION_TARGET"),
        }
        os.environ["SAAS_IDENTITY_ENABLED"] = "true"
        os.environ["AI_COMMERCE_AUTH_JWT_SECRET"] = "test-secret-key-for-identity-tenancy-220-very-long"
        os.environ.pop("AI_COMMERCE_MIGRATION_TARGET", None)

        self.temp_directory = tempfile.TemporaryDirectory()
        database_path = Path(self.temp_directory.name) / "identity.db"
        self.engine = create_engine(f"sqlite:///{database_path}")
        run_database_migrations(
            self.engine,
            target_revision=IDENTITY_TENANCY_REVISION,
        )
        self.session_factory = sessionmaker(bind=self.engine)
        self.repository = IdentityRepository(session_factory=self.session_factory)
        self.service = AuthService(repository=self.repository)

    def tearDown(self):
        self.engine.dispose()
        self.temp_directory.cleanup()
        for key, value in self.previous.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value

    def _register(self):
        return self.service.register(
            email="owner@example.com",
            password="SenhaSegura123!",
            full_name="Owner Teste",
            organization_name="Loja Teste",
        )

    def test_safe_default_does_not_apply_identity_migration(self):
        temp = tempfile.TemporaryDirectory()
        try:
            engine = create_engine(f"sqlite:///{Path(temp.name) / 'safe.db'}")
            result = run_database_migrations(engine)
            tables = set(inspect(engine).get_table_names())
            self.assertEqual(result["revision"], LIVE_CONNECTOR_SECURITY_REVISION)
            self.assertNotIn("users", tables)
            self.assertNotIn("organizations", tables)
            engine.dispose()
        finally:
            temp.cleanup()

    def test_explicit_identity_target_creates_only_additive_tables(self):
        tables = set(inspect(self.engine).get_table_names())
        self.assertTrue(
            {"users", "organizations", "organization_members", "user_sessions"}.issubset(tables)
        )
        self.assertIn("marketplace_oauth_sessions", tables)
        with self.engine.connect() as connection:
            revision = connection.exec_driver_sql(
                "SELECT version_num FROM alembic_version"
            ).scalar_one()
        self.assertEqual(revision, IDENTITY_TENANCY_REVISION)

    def test_database_at_0007_is_never_downgraded_by_safe_default(self):
        result = run_database_migrations(self.engine)
        self.assertEqual(result["revision"], IDENTITY_TENANCY_REVISION)
        self.assertEqual(result["action"], "database_ahead_of_safe_default")
        self.assertTrue(inspect(self.engine).has_table("users"))

    def test_register_creates_owner_org_and_revocable_session(self):
        result = self._register()
        self.assertEqual(result["role"], "OWNER")
        self.assertEqual(result["user"]["email"], "owner@example.com")
        self.assertEqual(result["organization"]["name"], "Loja Teste")
        self.assertTrue(result["access_token"])
        self.assertTrue(result["refresh_token"])

        identity = self.service.authenticate_access(result["access_token"])
        self.assertEqual(identity["user"]["user_id"], result["user"]["user_id"])
        self.assertEqual(
            identity["organization"]["organization_id"],
            result["organization"]["organization_id"],
        )

    def test_password_is_argon2_hash_not_plaintext(self):
        self._register()
        db = self.session_factory()
        try:
            record = db.query(UserModel).one()
            self.assertNotEqual(record.password_hash, "SenhaSegura123!")
            self.assertTrue(record.password_hash.startswith("$argon2"))
        finally:
            db.close()

    def test_duplicate_email_is_rejected(self):
        self._register()
        with self.assertRaises(IdentityConflictError):
            self.service.register(
                email="OWNER@example.com",
                password="OutraSenha123!",
                full_name="Outro",
                organization_name="Outra Loja",
            )

    def test_login_rejects_wrong_password(self):
        self._register()
        with self.assertRaises(InvalidCredentialsError):
            self.service.login(email="owner@example.com", password="senha-errada")

    def test_refresh_rotates_token(self):
        created = self._register()
        refreshed = self.service.refresh(created["refresh_token"])
        self.assertNotEqual(created["refresh_token"], refreshed["refresh_token"])
        self.assertIsNone(
            self.repository.get_session_by_refresh_hash(
                hash_refresh_token(created["refresh_token"])
            )
        )
        self.assertIsNotNone(
            self.repository.get_session_by_refresh_hash(
                hash_refresh_token(refreshed["refresh_token"])
            )
        )

    def test_logout_revokes_access_session(self):
        created = self._register()
        identity = self.service.authenticate_access(created["access_token"])
        self.service.logout(identity["session_id"])
        with self.assertRaises(InvalidSessionError):
            self.service.authenticate_access(created["access_token"])

    def test_members_endpoint_data_is_tenant_scoped(self):
        created = self._register()
        members = self.service.list_current_members(
            created["organization"]["organization_id"]
        )
        self.assertEqual(len(members), 1)
        self.assertEqual(members[0]["role"], "OWNER")
        self.assertEqual(members[0]["email"], "owner@example.com")

    def test_feature_flag_blocks_runtime(self):
        os.environ["SAAS_IDENTITY_ENABLED"] = "false"
        with self.assertRaises(IdentityFeatureDisabled):
            self.service.login(email="owner@example.com", password="SenhaSegura123!")

    def test_enabled_runtime_refuses_database_without_0007(self):
        temp = tempfile.TemporaryDirectory()
        try:
            engine = create_engine(f"sqlite:///{Path(temp.name) / 'no_identity.db'}")
            run_database_migrations(engine)
            repository = IdentityRepository(session_factory=sessionmaker(bind=engine))
            service = AuthService(repository=repository)
            with self.assertRaises(IdentitySchemaUnavailable):
                service.login(email="owner@example.com", password="SenhaSegura123!")
            engine.dispose()
        finally:
            temp.cleanup()

    def test_auth_routes_are_registered(self):
        paths = {route.path for route in auth_router.routes}
        self.assertTrue(
            {
                "/auth/status",
                "/auth/register",
                "/auth/login",
                "/auth/refresh",
                "/auth/logout",
                "/auth/me",
                "/organizations/current",
                "/organizations/current/members",
            }.issubset(paths)
        )


if __name__ == "__main__":
    unittest.main()

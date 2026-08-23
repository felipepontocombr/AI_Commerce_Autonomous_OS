from __future__ import annotations

from datetime import datetime
from datetime import timedelta
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")

from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.api.marketplace_oauth import _require_simulated_oauth_enabled
from app.connectors.oauth.simulated_transport import SimulatedOAuthTransport
from app.database.migration_runner import run_database_migrations
from app.models.marketplace_connector import MarketplaceConnectorAccountModel
from app.models.marketplace_live_connector import MarketplaceOAuthSessionModel
from app.models.runtime_secret import RuntimeSecretRecordModel
from app.repositories.marketplace_connector_repository import (
    MarketplaceConnectorRepository,
)
from app.repositories.marketplace_oauth_repository import (
    MarketplaceOAuthRepository,
)
from app.repositories.runtime_secret_repository import RuntimeSecretRepository
from app.services.marketplace_connector_service import (
    MarketplaceConnectorService,
)
from app.services.marketplace_oauth_service import (
    MarketplaceOAuthReauthRequiredError,
)
from app.services.marketplace_oauth_service import MarketplaceOAuthService
from app.services.marketplace_oauth_service import (
    MarketplaceOAuthSessionConflictError,
)
from app.services.marketplace_oauth_service import (
    MarketplaceOAuthSessionExpiredError,
)
from app.services.marketplace_oauth_service import (
    MarketplaceOAuthSessionNotFoundError,
)
from app.services.marketplace_oauth_service import (
    MarketplaceOAuthValidationError,
)
from app.services.marketplace_oauth_service import (
    MarketplaceOAuthVersionConflictError,
)
from app.services.marketplace_oauth_service import (
    MarketplaceOAuthRefreshUncertainError,
)
from app.services.runtime_secret_service import RuntimeSecretDeletedError
from app.services.runtime_secret_service import RuntimeSecretKeyRing
from app.services.runtime_secret_service import RuntimeSecretStore


class MarketplaceOAuthTestCase(unittest.TestCase):
    def setUp(self):
        self.temp_directory = tempfile.TemporaryDirectory()
        database_path = Path(self.temp_directory.name) / "oauth_test.db"
        self.engine = create_engine(f"sqlite:///{database_path}")
        run_database_migrations(self.engine)
        self.session_factory = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=self.engine,
        )
        self.oauth_repository = MarketplaceOAuthRepository(
            self.session_factory
        )
        self.account_repository = MarketplaceConnectorRepository(
            self.session_factory
        )
        self.secret_repository = RuntimeSecretRepository(
            self.session_factory
        )
        self.secret_store = RuntimeSecretStore(
            repository=self.secret_repository,
            key_ring=RuntimeSecretKeyRing(
                {"oauth-test-key": b"O" * 32},
                "oauth-test-key",
            ),
        )
        self.transport = SimulatedOAuthTransport()
        self.redirect_uri = "https://app.example.test/oauth/callback"
        self.now = datetime(2026, 8, 5, 20, 0, 0)
        self.service = MarketplaceOAuthService(
            oauth_repository=self.oauth_repository,
            account_repository=self.account_repository,
            secret_store=self.secret_store,
            transport=self.transport,
            allowed_redirect_uris={self.redirect_uri},
            session_ttl_seconds=600,
            now_factory=lambda: self.now,
        )

    def tearDown(self):
        self.engine.dispose()
        self.temp_directory.cleanup()

    def _start(self, **overrides):
        payload = {
            "redirect_uri": self.redirect_uri,
            "display_name": "Conta OAuth simulada",
        }
        payload.update(overrides)
        started = self.service.start_authorization(**payload)
        session = self.oauth_repository.get_session(
            started["oauth_session_id"]
        )
        context = self.secret_store.resolve_json(
            session["pkce_secret_reference"]
        )
        return started, session, context

    def _bundle(self, suffix="1", user_id="123456"):
        return {
            "access_token": f"access-secret-{suffix}",
            "refresh_token": f"refresh-secret-{suffix}",
            "token_type": "Bearer",
            "expires_in": 21600,
            "scope": "offline_access read",
            "user_id": user_id,
        }

    def _identity(self, user_id="123456", nickname="seller-test"):
        return {
            "user_id": user_id,
            "nickname": nickname,
            "site_id": "MLB",
        }

    def _complete(
        self,
        *,
        suffix="1",
        user_id="123456",
        identity_user_id=None,
        start_overrides=None,
    ):
        started, session, context = self._start(
            **(start_overrides or {})
        )
        code = f"code-{suffix}-{started['oauth_session_id']}"
        self.transport.register_authorization_code(
            code=code,
            code_verifier=context["code_verifier"],
            redirect_uri=self.redirect_uri,
            token_bundle=self._bundle(suffix, user_id=user_id),
            identity=self._identity(
                user_id=identity_user_id or user_id,
                nickname=f"seller-{suffix}",
            ),
        )
        result = self.service.complete_callback(
            code=code,
            state=started["state"],
            redirect_uri=self.redirect_uri,
        )
        return result, started, session, context

    def _account(self, account_id):
        return self.account_repository.get_account(account_id)

    def test_start_persists_only_state_hash_and_encrypted_pkce(self):
        started, session, context = self._start()
        raw_secret = self.secret_repository.get_cipher_record(
            session["pkce_secret_reference"]
        )
        db = self.session_factory()
        try:
            row = db.query(MarketplaceOAuthSessionModel).one()
            self.assertNotEqual(row.state_hash, started["state"])
            self.assertNotIn(started["state"], json.dumps(session))
        finally:
            db.close()

        self.assertNotIn("code_verifier", started)
        self.assertNotIn(context["code_verifier"], raw_secret["ciphertext"])
        self.assertNotIn(context["code_verifier"], raw_secret["nonce"])
        self.assertEqual(started["code_challenge_method"], "S256")

    def test_start_rejects_redirect_outside_allowlist(self):
        with self.assertRaises(MarketplaceOAuthValidationError):
            self.service.start_authorization(
                redirect_uri="https://attacker.invalid/callback"
            )
        self.assertEqual(
            self.secret_repository.list_metadata(),
            [],
        )

    def test_start_generates_unique_state_and_challenge(self):
        first, _, _ = self._start()
        second, _, _ = self._start()
        self.assertNotEqual(first["state"], second["state"])
        self.assertNotEqual(
            first["code_challenge"],
            second["code_challenge"],
        )

    def test_callback_creates_disabled_api_account_and_uses_session(self):
        result, started, session, _ = self._complete()
        account = self._account(result["account_id"])
        stored_session = self.oauth_repository.get_session(
            started["oauth_session_id"]
        )
        pkce_metadata = self.secret_store.metadata(
            session["pkce_secret_reference"],
            include_deleted=True,
        )

        self.assertEqual(account["connector_type"], "api")
        self.assertEqual(account["status"], "DISABLED")
        self.assertFalse(account["sync_enabled"])
        self.assertIsNone(account["next_sync_at"])
        self.assertTrue(account["credential_reference"].startswith("secret://"))
        self.assertEqual(stored_session["status"], "USED")
        self.assertEqual(pkce_metadata["status"], "DELETED")
        self.assertEqual(result["oauth_status"], "CONNECTED_DISABLED")

    def test_callback_response_and_settings_do_not_expose_tokens(self):
        result, _, _, _ = self._complete(suffix="safe")
        account = self._account(result["account_id"])
        serialized = json.dumps(
            {"result": result, "settings": account["settings"]},
            sort_keys=True,
        )
        self.assertNotIn("access-secret-safe", serialized)
        self.assertNotIn("refresh-secret-safe", serialized)
        self.assertNotIn("credential_reference", result)
        self.assertNotIn("ciphertext", result)
        self.assertNotIn("nonce", result)

    def test_invalid_state_does_not_consume_valid_session(self):
        started, _, _ = self._start()
        with self.assertRaises(MarketplaceOAuthSessionNotFoundError):
            self.service.complete_callback(
                code="missing",
                state="invalid-state",
                redirect_uri=self.redirect_uri,
            )
        session = self.oauth_repository.get_session(
            started["oauth_session_id"]
        )
        self.assertEqual(session["status"], "PENDING")

    def test_callback_replay_is_rejected(self):
        _, started, _, _ = self._complete(suffix="replay")
        with self.assertRaises(MarketplaceOAuthSessionConflictError):
            self.service.complete_callback(
                code="another-code",
                state=started["state"],
                redirect_uri=self.redirect_uri,
            )

    def test_expired_session_is_marked_and_pkce_is_deleted(self):
        started, session, _ = self._start()
        self.now = self.now + timedelta(minutes=11)
        with self.assertRaises(MarketplaceOAuthSessionExpiredError):
            self.service.complete_callback(
                code="expired-code",
                state=started["state"],
                redirect_uri=self.redirect_uri,
            )
        stored = self.oauth_repository.get_session(started["oauth_session_id"])
        secret = self.secret_store.metadata(
            session["pkce_secret_reference"],
            include_deleted=True,
        )
        self.assertEqual(stored["status"], "EXPIRED")
        self.assertEqual(secret["status"], "DELETED")

    def test_invalid_code_marks_session_failed_and_deletes_pkce(self):
        started, session, _ = self._start()
        with self.assertRaises(MarketplaceOAuthValidationError):
            self.service.complete_callback(
                code="invalid-code",
                state=started["state"],
                redirect_uri=self.redirect_uri,
            )
        stored = self.oauth_repository.get_session(started["oauth_session_id"])
        secret = self.secret_store.metadata(
            session["pkce_secret_reference"],
            include_deleted=True,
        )
        self.assertEqual(stored["status"], "FAILED")
        self.assertEqual(secret["status"], "DELETED")

    def test_pkce_mismatch_is_rejected(self):
        started, session, context = self._start()
        code = "code-pkce-mismatch"
        self.transport.register_authorization_code(
            code=code,
            code_verifier=context["code_verifier"],
            redirect_uri=self.redirect_uri,
            token_bundle=self._bundle("pkce"),
            identity=self._identity(),
        )
        context["code_verifier"] = "X" * 64
        self.secret_store.rotate_json(
            session["pkce_secret_reference"],
            context,
            expected_version=1,
        )
        with self.assertRaises(MarketplaceOAuthValidationError):
            self.service.complete_callback(
                code=code,
                state=started["state"],
                redirect_uri=self.redirect_uri,
            )
        self.assertEqual(
            self.oauth_repository.get_session(started["oauth_session_id"])[
                "status"
            ],
            "FAILED",
        )

    def test_status_is_safe_and_connected_disabled(self):
        callback, _, _, _ = self._complete(suffix="status")
        status = self.service.status(callback["account_id"])
        self.assertEqual(status["oauth_status"], "CONNECTED_DISABLED")
        self.assertEqual(status["token_status"], "ACTIVE")
        self.assertEqual(status["token_version"], 1)
        self.assertFalse(status["sync_enabled"])
        self.assertNotIn("credential_reference", status)

    def test_refresh_rotates_token_bundle_and_version(self):
        callback, _, _, _ = self._complete(suffix="refresh1")
        account = self._account(callback["account_id"])
        reference = account["credential_reference"]
        before = self.secret_repository.get_cipher_record(reference)
        self.transport.register_refresh_token(
            refresh_token="refresh-secret-refresh1",
            token_bundle=self._bundle("refresh2"),
            identity=self._identity(),
        )
        result = self.service.refresh(
            callback["account_id"],
            expected_version=1,
        )
        after = self.secret_repository.get_cipher_record(reference)
        resolved = self.secret_store.resolve_json(reference)

        self.assertEqual(result["token_version"], 2)
        self.assertNotEqual(before["ciphertext"], after["ciphertext"])
        self.assertEqual(resolved["access_token"], "access-secret-refresh2")
        self.assertEqual(resolved["refresh_token"], "refresh-secret-refresh2")

    def test_refresh_rejects_stale_expected_version(self):
        callback, _, _, _ = self._complete(suffix="stale1")
        self.transport.register_refresh_token(
            refresh_token="refresh-secret-stale1",
            token_bundle=self._bundle("stale2"),
            identity=self._identity(),
        )
        self.service.refresh(callback["account_id"], expected_version=1)
        with self.assertRaises(MarketplaceOAuthVersionConflictError):
            self.service.refresh(callback["account_id"], expected_version=1)

    def test_invalid_refresh_marks_reauthorization_required(self):
        callback, _, _, _ = self._complete(suffix="invalid-refresh")
        self.transport.register_refresh_token(
            refresh_token="refresh-secret-invalid-refresh",
            error="invalid",
        )
        with self.assertRaises(MarketplaceOAuthReauthRequiredError):
            self.service.refresh(callback["account_id"], expected_version=1)
        account = self._account(callback["account_id"])
        status = self.service.status(callback["account_id"])
        self.assertEqual(account["status"], "ERROR")
        self.assertFalse(account["sync_enabled"])
        self.assertEqual(status["oauth_status"], "REAUTH_REQUIRED")
        self.assertEqual(status["token_version"], 1)

    def test_uncertain_refresh_does_not_rotate_token(self):
        callback, _, _, _ = self._complete(suffix="uncertain")
        account = self._account(callback["account_id"])
        reference = account["credential_reference"]
        before = self.secret_repository.get_cipher_record(reference)
        self.transport.register_refresh_token(
            refresh_token="refresh-secret-uncertain",
            error="uncertain",
        )
        with self.assertRaises(MarketplaceOAuthRefreshUncertainError):
            self.service.refresh(callback["account_id"], expected_version=1)
        after = self.secret_repository.get_cipher_record(reference)
        status = self.service.status(callback["account_id"])
        self.assertEqual(before["ciphertext"], after["ciphertext"])
        self.assertEqual(after["version"], 1)
        self.assertEqual(status["oauth_status"], "ERROR")

    def test_disconnect_soft_deletes_token_and_disables_account(self):
        callback, _, _, _ = self._complete(suffix="disconnect")
        account = self._account(callback["account_id"])
        reference = account["credential_reference"]
        result = self.service.disconnect(
            callback["account_id"],
            expected_version=1,
        )
        metadata = self.secret_store.metadata(reference, include_deleted=True)
        updated = self._account(callback["account_id"])

        self.assertEqual(metadata["status"], "DELETED")
        self.assertEqual(metadata["version"], 2)
        self.assertEqual(result["oauth_status"], "DISCONNECTED")
        self.assertEqual(updated["status"], "DISABLED")
        self.assertFalse(updated["sync_enabled"])
        with self.assertRaises(RuntimeSecretDeletedError):
            self.secret_store.resolve_json(reference)
        self.assertTrue(self.transport.was_revoked("access-secret-disconnect"))

    def test_cancel_session_soft_deletes_pkce_context(self):
        started, session, _ = self._start()
        cancelled = self.service.cancel_session(started["oauth_session_id"])
        metadata = self.secret_store.metadata(
            session["pkce_secret_reference"],
            include_deleted=True,
        )
        self.assertEqual(cancelled["status"], "CANCELLED")
        self.assertEqual(metadata["status"], "DELETED")
        with self.assertRaises(MarketplaceOAuthSessionConflictError):
            self.service.cancel_session(started["oauth_session_id"])

    def test_reauthorization_reuses_account_with_new_secret_reference(self):
        first, _, _, _ = self._complete(suffix="reauth1")
        account_before = self._account(first["account_id"])
        old_reference = account_before["credential_reference"]
        self.service.disconnect(first["account_id"], expected_version=1)

        second, _, _, _ = self._complete(
            suffix="reauth2",
            start_overrides={"account_id": first["account_id"]},
        )
        account_after = self._account(second["account_id"])
        old_metadata = self.secret_store.metadata(
            old_reference,
            include_deleted=True,
        )
        new_metadata = self.secret_store.metadata(
            account_after["credential_reference"]
        )

        self.assertEqual(second["account_id"], first["account_id"])
        self.assertNotEqual(
            account_after["credential_reference"],
            old_reference,
        )
        self.assertEqual(old_metadata["status"], "DELETED")
        self.assertEqual(new_metadata["status"], "ACTIVE")

    def test_identity_mismatch_rejects_callback(self):
        started, session, context = self._start()
        self.transport.register_authorization_code(
            code="identity-mismatch",
            code_verifier=context["code_verifier"],
            redirect_uri=self.redirect_uri,
            token_bundle=self._bundle("mismatch", user_id="111"),
            identity=self._identity(user_id="222"),
        )
        with self.assertRaises(MarketplaceOAuthValidationError):
            self.service.complete_callback(
                code="identity-mismatch",
                state=started["state"],
                redirect_uri=self.redirect_uri,
            )
        self.assertEqual(
            self.oauth_repository.get_session(started["oauth_session_id"])[
                "status"
            ],
            "FAILED",
        )
        self.assertEqual(
            self.secret_store.metadata(
                session["pkce_secret_reference"],
                include_deleted=True,
            )["status"],
            "DELETED",
        )
        self.assertEqual(self.account_repository.list_accounts(), [])

    def test_api_account_cannot_be_enabled_while_live_flags_are_off(self):
        callback, _, _, _ = self._complete(suffix="blocked-enable")
        connector_service = MarketplaceConnectorService(
            repository=self.account_repository
        )
        with patch.dict(
            os.environ,
            {
                "MARKETPLACE_LIVE_CONNECTORS_ENABLED": "false",
                "MERCADO_LIVRE_SYNC_ENABLED": "false",
            },
            clear=False,
        ):
            with self.assertRaises(ValueError):
                connector_service.set_enabled(callback["account_id"], True)
        self.assertFalse(
            self._account(callback["account_id"])["sync_enabled"]
        )

    def test_feature_flag_guard_rejects_disabled_oauth(self):
        with patch.dict(
            os.environ,
            {
                "MERCADO_LIVRE_OAUTH_ENABLED": "false",
                "MERCADO_LIVRE_OAUTH_TRANSPORT": "disabled",
            },
            clear=False,
        ):
            with self.assertRaises(HTTPException) as context:
                _require_simulated_oauth_enabled()
        self.assertEqual(context.exception.status_code, 503)

    def test_repository_preserves_explicit_null_next_sync(self):
        account = self.account_repository.create_account(
            {
                "account_id": "mca_explicit_null",
                "marketplace": "mercado_livre",
                "display_name": "Explicit null",
                "external_account_id": "null-1",
                "connector_type": "api",
                "credential_reference": "secret://test/null/account/token",
                "settings": {},
                "status": "DISABLED",
                "sync_enabled": False,
                "next_sync_at": None,
            }
        )
        self.assertIsNone(account["next_sync_at"])

    def test_simulated_flow_performs_no_socket_calls(self):
        with patch("socket.socket", side_effect=AssertionError("network used")):
            callback, _, _, _ = self._complete(suffix="no-network")
            self.assertEqual(
                callback["oauth_status"],
                "CONNECTED_DISABLED",
            )

    def test_oauth_tables_remain_without_destructive_deletes(self):
        callback, started, _, _ = self._complete(suffix="audit")
        self.service.disconnect(callback["account_id"], expected_version=1)
        db = self.session_factory()
        try:
            self.assertEqual(db.query(MarketplaceOAuthSessionModel).count(), 1)
            self.assertEqual(db.query(MarketplaceConnectorAccountModel).count(), 1)
            self.assertEqual(db.query(RuntimeSecretRecordModel).count(), 2)
            session = (
                db.query(MarketplaceOAuthSessionModel)
                .filter(
                    MarketplaceOAuthSessionModel.oauth_session_id
                    == started["oauth_session_id"]
                )
                .one()
            )
            self.assertEqual(session.status, "USED")
            statuses = sorted(
                row.status for row in db.query(RuntimeSecretRecordModel).all()
            )
            self.assertEqual(statuses, ["DELETED", "DELETED"])
        finally:
            db.close()


if __name__ == "__main__":
    unittest.main()

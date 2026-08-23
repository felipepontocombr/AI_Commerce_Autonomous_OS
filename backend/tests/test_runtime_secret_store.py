import base64
import json
import os
import tempfile
from pathlib import Path
import unittest

os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.connectors.credentials import CredentialReferenceResolver
from app.database.migration_runner import run_database_migrations
from app.models.runtime_secret import RuntimeSecretRecordModel
from app.repositories.runtime_secret_repository import (
    RuntimeSecretAlreadyExistsError,
)
from app.repositories.runtime_secret_repository import RuntimeSecretRepository
from app.repositories.runtime_secret_repository import (
    RuntimeSecretVersionConflictError,
)
from app.services.runtime_secret_service import (
    ACTIVE_SECRET_KEY_ID_ENV,
)
from app.services.runtime_secret_service import (
    RuntimeSecretConfigurationError,
)
from app.services.runtime_secret_service import RuntimeSecretDeletedError
from app.services.runtime_secret_service import RuntimeSecretIntegrityError
from app.services.runtime_secret_service import RuntimeSecretKeyRing
from app.services.runtime_secret_service import (
    RuntimeSecretKeyUnavailableError,
)
from app.services.runtime_secret_service import RuntimeSecretStore
from app.services.runtime_secret_service import RuntimeSecretValueError
from app.services.runtime_secret_service import SECRET_KEY_RING_ENV


def encode_key(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).decode("ascii").rstrip("=")


class RuntimeSecretStoreTestCase(unittest.TestCase):
    def setUp(self):
        self.temp_directory = tempfile.TemporaryDirectory()
        database_path = Path(self.temp_directory.name) / "secrets_test.db"
        self.engine = create_engine(f"sqlite:///{database_path}")
        run_database_migrations(self.engine)
        self.session_factory = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=self.engine,
        )
        self.repository = RuntimeSecretRepository(self.session_factory)
        self.key_ring = RuntimeSecretKeyRing(
            {"test-key-v1": b"K" * 32},
            "test-key-v1",
        )
        self.store = RuntimeSecretStore(
            repository=self.repository,
            key_ring=self.key_ring,
        )

    def tearDown(self):
        self.engine.dispose()
        self.temp_directory.cleanup()

    def _raw_record(self, reference):
        db = self.session_factory()
        try:
            return (
                db.query(RuntimeSecretRecordModel)
                .filter(
                    RuntimeSecretRecordModel.secret_reference == reference
                )
                .one()
            )
        finally:
            db.close()

    def test_stores_text_encrypted_and_returns_safe_metadata(self):
        reference = "secret://marketplace/test/account-1"
        plaintext = "access-token-super-secret"

        metadata = self.store.create_text(reference, plaintext)
        raw = self._raw_record(reference)

        self.assertEqual(self.store.resolve_text(reference), plaintext)
        self.assertEqual(metadata["version"], 1)
        self.assertEqual(metadata["status"], "ACTIVE")
        self.assertNotIn("ciphertext", metadata)
        self.assertNotIn("nonce", metadata)
        self.assertNotIn(plaintext, raw.ciphertext)
        self.assertNotIn(plaintext, raw.nonce)

    def test_json_bundle_round_trip(self):
        reference = "secret://marketplace/test/oauth-bundle"
        bundle = {
            "access_token": "access-value",
            "refresh_token": "refresh-value",
            "expires_in": 21600,
        }

        self.store.create_json(reference, bundle)

        self.assertEqual(self.store.resolve_json(reference), bundle)
        with self.assertRaises(RuntimeSecretValueError):
            self.store.resolve_text(reference)

    def test_same_plaintext_uses_random_nonce(self):
        first_reference = "secret://marketplace/test/random-1"
        second_reference = "secret://marketplace/test/random-2"

        self.store.create_text(first_reference, "same-secret")
        self.store.create_text(second_reference, "same-secret")
        first = self.repository.get_cipher_record(first_reference)
        second = self.repository.get_cipher_record(second_reference)

        self.assertNotEqual(first["nonce"], second["nonce"])
        self.assertNotEqual(first["ciphertext"], second["ciphertext"])

    def test_rotation_is_versioned_and_replaces_ciphertext(self):
        reference = "secret://marketplace/test/rotation"
        self.store.create_text(reference, "old-value")
        before = self.repository.get_cipher_record(reference)

        metadata = self.store.rotate_text(
            reference,
            "new-value",
            expected_version=1,
        )
        after = self.repository.get_cipher_record(reference)

        self.assertEqual(metadata["version"], 2)
        self.assertEqual(self.store.resolve_text(reference), "new-value")
        self.assertNotEqual(before["ciphertext"], after["ciphertext"])
        self.assertIsNotNone(metadata["rotated_at"])

    def test_rotation_rejects_stale_expected_version(self):
        reference = "secret://marketplace/test/stale-rotation"
        self.store.create_text(reference, "first")
        self.store.rotate_text(reference, "second", expected_version=1)

        with self.assertRaises(RuntimeSecretVersionConflictError):
            self.store.rotate_text(reference, "third", expected_version=1)

        self.assertEqual(self.store.resolve_text(reference), "second")

    def test_delete_overwrites_current_ciphertext_and_blocks_resolution(self):
        reference = "secret://marketplace/test/delete"
        self.store.create_text(reference, "delete-me")
        before = self.repository.get_cipher_record(reference)

        metadata = self.store.delete(reference, expected_version=1)
        after = self.repository.get_cipher_record(
            reference,
            include_deleted=True,
        )

        self.assertEqual(metadata["status"], "DELETED")
        self.assertEqual(metadata["version"], 2)
        self.assertNotEqual(before["ciphertext"], after["ciphertext"])
        with self.assertRaises(RuntimeSecretDeletedError):
            self.store.resolve_text(reference)

    def test_tampered_ciphertext_fails_integrity_check(self):
        reference = "secret://marketplace/test/tamper"
        self.store.create_text(reference, "untampered")

        db = self.session_factory()
        try:
            record = (
                db.query(RuntimeSecretRecordModel)
                .filter(
                    RuntimeSecretRecordModel.secret_reference == reference
                )
                .one()
            )
            raw = bytearray(
                base64.urlsafe_b64decode(
                    record.ciphertext
                    + "=" * ((4 - len(record.ciphertext) % 4) % 4)
                )
            )
            raw[0] ^= 1
            record.ciphertext = encode_key(bytes(raw))
            db.commit()
        finally:
            db.close()

        with self.assertRaises(RuntimeSecretIntegrityError):
            self.store.resolve_text(reference)

    def test_ciphertext_cannot_be_swapped_between_references(self):
        first_reference = "secret://marketplace/test/aad-1"
        second_reference = "secret://marketplace/test/aad-2"
        self.store.create_text(first_reference, "first-secret")
        self.store.create_text(second_reference, "second-secret")

        db = self.session_factory()
        try:
            first = (
                db.query(RuntimeSecretRecordModel)
                .filter(
                    RuntimeSecretRecordModel.secret_reference
                    == first_reference
                )
                .one()
            )
            second = (
                db.query(RuntimeSecretRecordModel)
                .filter(
                    RuntimeSecretRecordModel.secret_reference
                    == second_reference
                )
                .one()
            )
            first.ciphertext = second.ciphertext
            first.nonce = second.nonce
            first.key_id = second.key_id
            db.commit()
        finally:
            db.close()

        with self.assertRaises(RuntimeSecretIntegrityError):
            self.store.resolve_text(first_reference)

    def test_missing_historical_key_is_explicit(self):
        reference = "secret://marketplace/test/historical-key"
        self.store.create_text(reference, "value")
        other_store = RuntimeSecretStore(
            repository=self.repository,
            key_ring=RuntimeSecretKeyRing(
                {"test-key-v2": b"Z" * 32},
                "test-key-v2",
            ),
        )

        with self.assertRaises(RuntimeSecretKeyUnavailableError):
            other_store.resolve_text(reference)

    def test_duplicate_reference_is_rejected(self):
        reference = "secret://marketplace/test/duplicate"
        self.store.create_text(reference, "first")

        with self.assertRaises(RuntimeSecretAlreadyExistsError):
            self.store.create_text(reference, "second")

    def test_invalid_reference_is_rejected(self):
        for reference in (
            "secret://",
            "secret://single-segment",
            "secret://bad path/value",
            "env://NOT_SECRET",
        ):
            with self.subTest(reference=reference):
                with self.assertRaises(RuntimeSecretValueError):
                    self.store.create_text(reference, "value")

    def test_key_ring_from_environment(self):
        old_ring = os.environ.get(SECRET_KEY_RING_ENV)
        old_active = os.environ.get(ACTIVE_SECRET_KEY_ID_ENV)
        try:
            os.environ[SECRET_KEY_RING_ENV] = json.dumps(
                {"env-key-v1": encode_key(b"E" * 32)}
            )
            os.environ[ACTIVE_SECRET_KEY_ID_ENV] = "env-key-v1"
            key_ring = RuntimeSecretKeyRing.from_environment()

            self.assertEqual(key_ring.active_key_id, "env-key-v1")
            self.assertEqual(key_ring.active_key(), b"E" * 32)
        finally:
            if old_ring is None:
                os.environ.pop(SECRET_KEY_RING_ENV, None)
            else:
                os.environ[SECRET_KEY_RING_ENV] = old_ring
            if old_active is None:
                os.environ.pop(ACTIVE_SECRET_KEY_ID_ENV, None)
            else:
                os.environ[ACTIVE_SECRET_KEY_ID_ENV] = old_active

    def test_invalid_key_length_is_rejected(self):
        with self.assertRaises(RuntimeSecretConfigurationError):
            RuntimeSecretKeyRing({"short": b"x" * 16}, "short")

    def test_credential_resolver_supports_secret_and_env_references(self):
        reference = "secret://marketplace/test/credential-resolver"
        self.store.create_text(reference, "secret-credential")
        resolver = CredentialReferenceResolver(secret_store=self.store)

        self.assertEqual(resolver.resolve(reference), "secret-credential")

        old_value = os.environ.get("TEST_RUNTIME_ENV_CREDENTIAL")
        try:
            os.environ["TEST_RUNTIME_ENV_CREDENTIAL"] = "env-credential"
            self.assertEqual(
                resolver.resolve("env://TEST_RUNTIME_ENV_CREDENTIAL"),
                "env-credential",
            )
        finally:
            if old_value is None:
                os.environ.pop("TEST_RUNTIME_ENV_CREDENTIAL", None)
            else:
                os.environ["TEST_RUNTIME_ENV_CREDENTIAL"] = old_value

    def test_list_metadata_never_exposes_cipher_material(self):
        self.store.create_text(
            "secret://marketplace/test/list-safe",
            "never-list-me",
        )

        records = self.repository.list_metadata()

        self.assertEqual(len(records), 1)
        self.assertNotIn("ciphertext", records[0])
        self.assertNotIn("nonce", records[0])
        self.assertNotIn("never-list-me", json.dumps(records[0]))


if __name__ == "__main__":
    unittest.main()

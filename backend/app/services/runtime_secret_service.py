from __future__ import annotations

import base64
from dataclasses import dataclass
import json
import os
import re
import secrets
from typing import Any

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.repositories.runtime_secret_repository import (
    RuntimeSecretAlreadyExistsError,
)
from app.repositories.runtime_secret_repository import (
    RuntimeSecretNotFoundError,
)
from app.repositories.runtime_secret_repository import RuntimeSecretRepository
from app.repositories.runtime_secret_repository import (
    RuntimeSecretVersionConflictError,
)


SECRET_PROVIDER = "database_aesgcm"
SECRET_KEY_RING_ENV = "AI_COMMERCE_SECRET_KEYS_JSON"
ACTIVE_SECRET_KEY_ID_ENV = "AI_COMMERCE_ACTIVE_SECRET_KEY_ID"
SINGLE_SECRET_KEY_ENV = "AI_COMMERCE_SECRET_MASTER_KEY_B64"
SINGLE_SECRET_KEY_ID_ENV = "AI_COMMERCE_SECRET_KEY_ID"
SECRET_REFERENCE_PATTERN = re.compile(
    r"^secret://[A-Za-z0-9][A-Za-z0-9._-]*"
    r"(?:/[A-Za-z0-9][A-Za-z0-9._-]*)+$"
)


class RuntimeSecretError(RuntimeError):
    code = "RUNTIME_SECRET_ERROR"


class RuntimeSecretConfigurationError(RuntimeSecretError):
    code = "SECRET_PROVIDER_NOT_CONFIGURED"


class RuntimeSecretKeyUnavailableError(RuntimeSecretError):
    code = "SECRET_KEY_NOT_AVAILABLE"


class RuntimeSecretIntegrityError(RuntimeSecretError):
    code = "SECRET_INTEGRITY_CHECK_FAILED"


class RuntimeSecretValueError(RuntimeSecretError):
    code = "SECRET_VALUE_INVALID"


class RuntimeSecretDeletedError(RuntimeSecretError):
    code = "SECRET_REFERENCE_DELETED"


@dataclass(frozen=True)
class EncryptedRuntimeSecret:
    ciphertext: str
    nonce: str
    key_id: str
    version: int
    provider: str = SECRET_PROVIDER


class RuntimeSecretKeyRing:
    """Validated in-memory key ring loaded from an external environment."""

    def __init__(self, keys: dict[str, bytes], active_key_id: str):
        normalized: dict[str, bytes] = {}
        for key_id, key in keys.items():
            clean_id = str(key_id).strip()
            if not clean_id:
                raise RuntimeSecretConfigurationError(
                    "Identificador de chave vazio"
                )
            if not isinstance(key, bytes) or len(key) != 32:
                raise RuntimeSecretConfigurationError(
                    "Cada chave AES-GCM deve possuir 32 bytes"
                )
            normalized[clean_id] = key

        clean_active = str(active_key_id).strip()
        if not normalized or clean_active not in normalized:
            raise RuntimeSecretConfigurationError(
                "A chave ativa não está disponível no key ring"
            )

        self._keys = normalized
        self.active_key_id = clean_active

    @classmethod
    def from_environment(cls) -> "RuntimeSecretKeyRing":
        key_ring_json = os.getenv(SECRET_KEY_RING_ENV, "").strip()
        active_key_id = os.getenv(ACTIVE_SECRET_KEY_ID_ENV, "").strip()

        if key_ring_json:
            try:
                raw_keys = json.loads(key_ring_json)
            except json.JSONDecodeError as exc:
                error = RuntimeSecretConfigurationError(
                    f"{SECRET_KEY_RING_ENV} não contém JSON válido"
                )
                error.__cause__ = exc
                raise error
            if not isinstance(raw_keys, dict):
                raise RuntimeSecretConfigurationError(
                    f"{SECRET_KEY_RING_ENV} deve ser um objeto JSON"
                )
            if not active_key_id:
                raise RuntimeSecretConfigurationError(
                    f"{ACTIVE_SECRET_KEY_ID_ENV} não configurada"
                )
            decoded = {
                str(key_id): cls.decode_key(str(encoded))
                for key_id, encoded in raw_keys.items()
            }
            return cls(decoded, active_key_id)

        single_key = os.getenv(SINGLE_SECRET_KEY_ENV, "").strip()
        single_key_id = os.getenv(SINGLE_SECRET_KEY_ID_ENV, "").strip()
        if single_key and single_key_id:
            return cls(
                {single_key_id: cls.decode_key(single_key)},
                single_key_id,
            )

        raise RuntimeSecretConfigurationError(
            "Provider secret:// não configurado no ambiente"
        )

    @staticmethod
    def decode_key(encoded: str) -> bytes:
        try:
            return _b64decode(encoded)
        except (ValueError, TypeError) as exc:
            error = RuntimeSecretConfigurationError(
                "Chave AES-GCM possui codificação inválida"
            )
            error.__cause__ = exc
            raise error

    def active_key(self) -> bytes:
        return self._keys[self.active_key_id]

    def key_for(self, key_id: str) -> bytes:
        key = self._keys.get(str(key_id))
        if key is None:
            raise RuntimeSecretKeyUnavailableError(
                "A chave necessária para resolver o segredo não está disponível"
            )
        return key


class RuntimeSecretCipher:
    def __init__(self, key_ring: RuntimeSecretKeyRing):
        self.key_ring = key_ring

    def encrypt(
        self,
        *,
        secret_reference: str,
        plaintext: bytes,
        version: int,
    ) -> EncryptedRuntimeSecret:
        validate_secret_reference(secret_reference)
        if not isinstance(plaintext, bytes) or not plaintext:
            raise RuntimeSecretValueError(
                "O valor do segredo deve conter bytes não vazios"
            )
        if int(version) < 1:
            raise RuntimeSecretValueError(
                "A versão do segredo deve ser positiva"
            )

        key_id = self.key_ring.active_key_id
        nonce = os.urandom(12)
        aad = self._associated_data(
            secret_reference=secret_reference,
            key_id=key_id,
            version=int(version),
        )
        ciphertext = AESGCM(self.key_ring.active_key()).encrypt(
            nonce,
            plaintext,
            aad,
        )
        return EncryptedRuntimeSecret(
            ciphertext=_b64encode(ciphertext),
            nonce=_b64encode(nonce),
            key_id=key_id,
            version=int(version),
        )

    def decrypt(self, record: dict[str, Any]) -> bytes:
        try:
            provider = str(record["provider"])
            if provider != SECRET_PROVIDER:
                raise RuntimeSecretIntegrityError(
                    "Provider criptográfico não suportado"
                )
            secret_reference = str(record["secret_reference"])
            validate_secret_reference(secret_reference)
            key_id = str(record["key_id"])
            version = int(record["version"])
            nonce = _b64decode(str(record["nonce"]))
            ciphertext = _b64decode(str(record["ciphertext"]))
            if len(nonce) != 12:
                raise RuntimeSecretIntegrityError(
                    "Nonce AES-GCM inválido"
                )
            aad = self._associated_data(
                secret_reference=secret_reference,
                key_id=key_id,
                version=version,
            )
            return AESGCM(self.key_ring.key_for(key_id)).decrypt(
                nonce,
                ciphertext,
                aad,
            )
        except RuntimeSecretError:
            raise
        except (InvalidTag, KeyError, TypeError, ValueError) as exc:
            error = RuntimeSecretIntegrityError(
                "Falha de integridade ao resolver o segredo"
            )
            error.__cause__ = exc
            raise error

    @staticmethod
    def _associated_data(
        *,
        secret_reference: str,
        key_id: str,
        version: int,
    ) -> bytes:
        return _canonical_json_bytes(
            {
                "key_id": key_id,
                "provider": SECRET_PROVIDER,
                "secret_reference": secret_reference,
                "version": int(version),
            }
        )


class RuntimeSecretStore:
    """Encrypted, versioned runtime secret store.

    Public methods return safe metadata only. Plaintext is returned solely by
    the explicit resolve methods and is never placed in model dictionaries.
    """

    def __init__(
        self,
        repository: RuntimeSecretRepository | None = None,
        key_ring: RuntimeSecretKeyRing | None = None,
    ):
        self.repository = repository or RuntimeSecretRepository()
        self.key_ring = key_ring or RuntimeSecretKeyRing.from_environment()
        self.cipher = RuntimeSecretCipher(self.key_ring)

    @classmethod
    def from_environment(
        cls,
        repository: RuntimeSecretRepository | None = None,
    ) -> "RuntimeSecretStore":
        return cls(
            repository=repository,
            key_ring=RuntimeSecretKeyRing.from_environment(),
        )

    def create_text(
        self,
        secret_reference: str,
        value: str,
    ) -> dict[str, Any]:
        envelope = self._text_envelope(value)
        encrypted = self.cipher.encrypt(
            secret_reference=secret_reference,
            plaintext=_canonical_json_bytes(envelope),
            version=1,
        )
        return self.repository.create(
            secret_reference=secret_reference,
            ciphertext=encrypted.ciphertext,
            nonce=encrypted.nonce,
            key_id=encrypted.key_id,
            provider=encrypted.provider,
        )

    def create_json(
        self,
        secret_reference: str,
        value: dict[str, Any],
    ) -> dict[str, Any]:
        envelope = self._json_envelope(value)
        encrypted = self.cipher.encrypt(
            secret_reference=secret_reference,
            plaintext=_canonical_json_bytes(envelope),
            version=1,
        )
        return self.repository.create(
            secret_reference=secret_reference,
            ciphertext=encrypted.ciphertext,
            nonce=encrypted.nonce,
            key_id=encrypted.key_id,
            provider=encrypted.provider,
        )

    def rotate_text(
        self,
        secret_reference: str,
        value: str,
        *,
        expected_version: int,
    ) -> dict[str, Any]:
        envelope = self._text_envelope(value)
        return self._rotate(
            secret_reference,
            envelope,
            expected_version=expected_version,
        )

    def rotate_json(
        self,
        secret_reference: str,
        value: dict[str, Any],
        *,
        expected_version: int,
    ) -> dict[str, Any]:
        envelope = self._json_envelope(value)
        return self._rotate(
            secret_reference,
            envelope,
            expected_version=expected_version,
        )

    def resolve_text(self, secret_reference: str) -> str:
        envelope = self._resolve_envelope(secret_reference)
        if envelope.get("value_type") != "text":
            raise RuntimeSecretValueError(
                "O segredo armazenado não possui formato de texto"
            )
        value = envelope.get("value")
        if not isinstance(value, str):
            raise RuntimeSecretIntegrityError(
                "Envelope de segredo textual inválido"
            )
        return value

    def resolve_json(self, secret_reference: str) -> dict[str, Any]:
        envelope = self._resolve_envelope(secret_reference)
        if envelope.get("value_type") != "json":
            raise RuntimeSecretValueError(
                "O segredo armazenado não possui formato JSON"
            )
        value = envelope.get("value")
        if not isinstance(value, dict):
            raise RuntimeSecretIntegrityError(
                "Envelope de segredo JSON inválido"
            )
        return value

    def metadata(
        self,
        secret_reference: str,
        *,
        include_deleted: bool = False,
    ) -> dict[str, Any]:
        record = self.repository.get_metadata(
            secret_reference,
            include_deleted=include_deleted,
        )
        if record is None:
            raise RuntimeSecretNotFoundError(
                "A referência de segredo não foi encontrada"
            )
        return record

    def delete(
        self,
        secret_reference: str,
        *,
        expected_version: int,
    ) -> dict[str, Any]:
        tombstone = {
            "schema_version": 1,
            "value_type": "deleted",
            "value": secrets.token_urlsafe(32),
        }
        encrypted = self.cipher.encrypt(
            secret_reference=secret_reference,
            plaintext=_canonical_json_bytes(tombstone),
            version=int(expected_version) + 1,
        )
        return self.repository.soft_delete(
            secret_reference=secret_reference,
            expected_version=int(expected_version),
            tombstone_ciphertext=encrypted.ciphertext,
            tombstone_nonce=encrypted.nonce,
            key_id=encrypted.key_id,
            provider=encrypted.provider,
        )

    def _rotate(
        self,
        secret_reference: str,
        envelope: dict[str, Any],
        *,
        expected_version: int,
    ) -> dict[str, Any]:
        encrypted = self.cipher.encrypt(
            secret_reference=secret_reference,
            plaintext=_canonical_json_bytes(envelope),
            version=int(expected_version) + 1,
        )
        return self.repository.rotate(
            secret_reference=secret_reference,
            expected_version=int(expected_version),
            ciphertext=encrypted.ciphertext,
            nonce=encrypted.nonce,
            key_id=encrypted.key_id,
            provider=encrypted.provider,
        )

    def _resolve_envelope(
        self,
        secret_reference: str,
    ) -> dict[str, Any]:
        validate_secret_reference(secret_reference)
        record = self.repository.get_cipher_record(
            secret_reference,
            include_deleted=True,
        )
        if record is None:
            raise RuntimeSecretNotFoundError(
                "A referência de segredo não foi encontrada"
            )
        if record["status"] == "DELETED":
            raise RuntimeSecretDeletedError(
                "A referência de segredo foi excluída"
            )
        plaintext = self.cipher.decrypt(record)
        try:
            envelope = json.loads(plaintext.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            error = RuntimeSecretIntegrityError(
                "Envelope criptografado inválido"
            )
            error.__cause__ = exc
            raise error
        if not isinstance(envelope, dict) or envelope.get("schema_version") != 1:
            raise RuntimeSecretIntegrityError(
                "Versão de envelope de segredo inválida"
            )
        return envelope

    @staticmethod
    def _text_envelope(value: str) -> dict[str, Any]:
        if not isinstance(value, str) or not value:
            raise RuntimeSecretValueError(
                "O segredo textual deve ser uma string não vazia"
            )
        return {
            "schema_version": 1,
            "value_type": "text",
            "value": value,
        }

    @staticmethod
    def _json_envelope(value: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(value, dict) or not value:
            raise RuntimeSecretValueError(
                "O segredo JSON deve ser um objeto não vazio"
            )
        try:
            _canonical_json_bytes(value)
        except (TypeError, ValueError) as exc:
            error = RuntimeSecretValueError(
                "O segredo JSON contém valores não serializáveis"
            )
            error.__cause__ = exc
            raise error
        return {
            "schema_version": 1,
            "value_type": "json",
            "value": value,
        }


def validate_secret_reference(reference: str) -> str:
    normalized = str(reference or "").strip()
    if not SECRET_REFERENCE_PATTERN.fullmatch(normalized):
        raise RuntimeSecretValueError(
            "Referência secret:// inválida"
        )
    return normalized


def _canonical_json_bytes(value: Any) -> bytes:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def _b64encode(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).decode("ascii").rstrip("=")


def _b64decode(value: str) -> bytes:
    normalized = str(value).strip()
    if not normalized:
        raise ValueError("Base64 vazio")
    padding = "=" * ((4 - len(normalized) % 4) % 4)
    return base64.b64decode(
        normalized + padding,
        altchars=b"-_",
        validate=True,
    )


__all__ = [
    "ACTIVE_SECRET_KEY_ID_ENV",
    "RuntimeSecretAlreadyExistsError",
    "RuntimeSecretConfigurationError",
    "RuntimeSecretDeletedError",
    "RuntimeSecretError",
    "RuntimeSecretIntegrityError",
    "RuntimeSecretKeyRing",
    "RuntimeSecretKeyUnavailableError",
    "RuntimeSecretNotFoundError",
    "RuntimeSecretStore",
    "RuntimeSecretValueError",
    "RuntimeSecretVersionConflictError",
    "SECRET_KEY_RING_ENV",
    "SINGLE_SECRET_KEY_ENV",
    "SINGLE_SECRET_KEY_ID_ENV",
]

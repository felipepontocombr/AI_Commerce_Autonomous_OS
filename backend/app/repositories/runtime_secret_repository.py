from __future__ import annotations

from datetime import datetime
from datetime import timezone
from typing import Any

from sqlalchemy.exc import IntegrityError

from app.database.connection import SessionLocal
from app.models.runtime_secret import RuntimeSecretRecordModel


def utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class RuntimeSecretRepositoryError(RuntimeError):
    code = "RUNTIME_SECRET_REPOSITORY_ERROR"


class RuntimeSecretAlreadyExistsError(RuntimeSecretRepositoryError):
    code = "SECRET_REFERENCE_ALREADY_EXISTS"


class RuntimeSecretNotFoundError(RuntimeSecretRepositoryError):
    code = "SECRET_REFERENCE_NOT_FOUND"


class RuntimeSecretVersionConflictError(RuntimeSecretRepositoryError):
    code = "SECRET_VERSION_CONFLICT"


class RuntimeSecretRepository:
    """Persist encrypted secret records without exposing secret material."""

    def __init__(self, session_factory=SessionLocal):
        self.session_factory = session_factory

    def create(
        self,
        *,
        secret_reference: str,
        ciphertext: str,
        nonce: str,
        key_id: str,
        provider: str = "database_aesgcm",
    ) -> dict[str, Any]:
        db = self.session_factory()
        try:
            record = RuntimeSecretRecordModel(
                secret_reference=secret_reference,
                provider=provider,
                ciphertext=ciphertext,
                nonce=nonce,
                key_id=key_id,
                version=1,
                status="ACTIVE",
                created_at=utc_now(),
                updated_at=utc_now(),
            )
            db.add(record)
            db.commit()
            db.refresh(record)
            return self.metadata_to_dict(record)
        except IntegrityError as exc:
            db.rollback()
            error = RuntimeSecretAlreadyExistsError(
                "A referência de segredo já existe"
            )
            error.__cause__ = exc
            raise error
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def get_cipher_record(
        self,
        secret_reference: str,
        *,
        include_deleted: bool = False,
    ) -> dict[str, Any] | None:
        db = self.session_factory()
        try:
            query = db.query(RuntimeSecretRecordModel).filter(
                RuntimeSecretRecordModel.secret_reference == secret_reference
            )
            if not include_deleted:
                query = query.filter(
                    RuntimeSecretRecordModel.status == "ACTIVE"
                )
            record = query.one_or_none()
            return self.cipher_record_to_dict(record) if record else None
        finally:
            db.close()

    def get_metadata(
        self,
        secret_reference: str,
        *,
        include_deleted: bool = False,
    ) -> dict[str, Any] | None:
        record = self.get_cipher_record(
            secret_reference,
            include_deleted=include_deleted,
        )
        if record is None:
            return None
        return self.safe_metadata_from_cipher_record(record)

    def list_metadata(
        self,
        *,
        status: str | None = None,
        limit: int = 500,
    ) -> list[dict[str, Any]]:
        db = self.session_factory()
        try:
            query = db.query(RuntimeSecretRecordModel)
            if status:
                query = query.filter(RuntimeSecretRecordModel.status == status)
            records = (
                query.order_by(
                    RuntimeSecretRecordModel.created_at.desc(),
                    RuntimeSecretRecordModel.id.desc(),
                )
                .limit(limit)
                .all()
            )
            return [self.metadata_to_dict(record) for record in records]
        finally:
            db.close()

    def rotate(
        self,
        *,
        secret_reference: str,
        expected_version: int,
        ciphertext: str,
        nonce: str,
        key_id: str,
        provider: str = "database_aesgcm",
    ) -> dict[str, Any]:
        db = self.session_factory()
        now = utc_now()
        try:
            record = (
                db.query(RuntimeSecretRecordModel)
                .filter(
                    RuntimeSecretRecordModel.secret_reference
                    == secret_reference
                )
                .with_for_update()
                .one_or_none()
            )
            if record is None:
                raise RuntimeSecretNotFoundError(
                    "A referência de segredo não foi encontrada"
                )
            if record.status != "ACTIVE":
                raise RuntimeSecretNotFoundError(
                    "A referência de segredo não está ativa"
                )
            if int(record.version) != int(expected_version):
                raise RuntimeSecretVersionConflictError(
                    "A versão do segredo mudou durante a rotação"
                )

            record.ciphertext = ciphertext
            record.nonce = nonce
            record.key_id = key_id
            record.provider = provider
            record.version = int(record.version) + 1
            record.rotated_at = now
            record.updated_at = now
            db.commit()
            db.refresh(record)
            return self.metadata_to_dict(record)
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def soft_delete(
        self,
        *,
        secret_reference: str,
        expected_version: int,
        tombstone_ciphertext: str,
        tombstone_nonce: str,
        key_id: str,
        provider: str = "database_aesgcm",
    ) -> dict[str, Any]:
        db = self.session_factory()
        now = utc_now()
        try:
            record = (
                db.query(RuntimeSecretRecordModel)
                .filter(
                    RuntimeSecretRecordModel.secret_reference
                    == secret_reference
                )
                .with_for_update()
                .one_or_none()
            )
            if record is None:
                raise RuntimeSecretNotFoundError(
                    "A referência de segredo não foi encontrada"
                )
            if record.status != "ACTIVE":
                raise RuntimeSecretNotFoundError(
                    "A referência de segredo não está ativa"
                )
            if int(record.version) != int(expected_version):
                raise RuntimeSecretVersionConflictError(
                    "A versão do segredo mudou durante a exclusão"
                )

            record.ciphertext = tombstone_ciphertext
            record.nonce = tombstone_nonce
            record.key_id = key_id
            record.provider = provider
            record.version = int(record.version) + 1
            record.status = "DELETED"
            record.rotated_at = now
            record.deleted_at = now
            record.updated_at = now
            db.commit()
            db.refresh(record)
            return self.metadata_to_dict(record)
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    @staticmethod
    def cipher_record_to_dict(
        record: RuntimeSecretRecordModel,
    ) -> dict[str, Any]:
        return {
            "id": record.id,
            "secret_reference": record.secret_reference,
            "provider": record.provider,
            "ciphertext": record.ciphertext,
            "nonce": record.nonce,
            "key_id": record.key_id,
            "version": int(record.version),
            "status": record.status,
            "created_at": record.created_at,
            "updated_at": record.updated_at,
            "rotated_at": record.rotated_at,
            "deleted_at": record.deleted_at,
        }

    @staticmethod
    def metadata_to_dict(
        record: RuntimeSecretRecordModel,
    ) -> dict[str, Any]:
        return {
            "id": record.id,
            "secret_reference": record.secret_reference,
            "provider": record.provider,
            "key_id": record.key_id,
            "version": int(record.version),
            "status": record.status,
            "created_at": (
                record.created_at.isoformat() if record.created_at else None
            ),
            "updated_at": (
                record.updated_at.isoformat() if record.updated_at else None
            ),
            "rotated_at": (
                record.rotated_at.isoformat() if record.rotated_at else None
            ),
            "deleted_at": (
                record.deleted_at.isoformat() if record.deleted_at else None
            ),
        }

    @staticmethod
    def safe_metadata_from_cipher_record(
        record: dict[str, Any],
    ) -> dict[str, Any]:
        return {
            "id": record["id"],
            "secret_reference": record["secret_reference"],
            "provider": record["provider"],
            "key_id": record["key_id"],
            "version": int(record["version"]),
            "status": record["status"],
            "created_at": (
                record["created_at"].isoformat()
                if record.get("created_at")
                else None
            ),
            "updated_at": (
                record["updated_at"].isoformat()
                if record.get("updated_at")
                else None
            ),
            "rotated_at": (
                record["rotated_at"].isoformat()
                if record.get("rotated_at")
                else None
            ),
            "deleted_at": (
                record["deleted_at"].isoformat()
                if record.get("deleted_at")
                else None
            ),
        }

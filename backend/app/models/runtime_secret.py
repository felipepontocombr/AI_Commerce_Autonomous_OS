from sqlalchemy import CheckConstraint
from sqlalchemy import Column
from sqlalchemy import DateTime
from sqlalchemy import Index
from sqlalchemy import Integer
from sqlalchemy import String
from sqlalchemy import Text
from sqlalchemy import func
from sqlalchemy import text

from app.database.connection import Base


class RuntimeSecretRecordModel(Base):
    __tablename__ = "runtime_secret_records"
    __table_args__ = (
        Index(
            "uq_runtime_secret_records_reference",
            "secret_reference",
            unique=True,
        ),
        Index(
            "ix_runtime_secret_records_status_key",
            "status",
            "key_id",
        ),
        CheckConstraint(
            "provider IN ('database_aesgcm')",
            name="ck_runtime_secret_records_provider",
        ),
        CheckConstraint(
            "status IN ('ACTIVE', 'DELETED')",
            name="ck_runtime_secret_records_status",
        ),
        CheckConstraint(
            "version >= 1",
            name="ck_runtime_secret_records_version_positive",
        ),
    )

    id = Column(Integer, primary_key=True)
    secret_reference = Column(String(255), nullable=False)
    provider = Column(
        String(64),
        nullable=False,
        default="database_aesgcm",
        server_default="database_aesgcm",
    )
    ciphertext = Column(Text, nullable=False)
    nonce = Column(String(64), nullable=False)
    key_id = Column(String(128), nullable=False, index=True)
    version = Column(
        Integer,
        nullable=False,
        default=1,
        server_default=text("1"),
    )
    status = Column(
        String(32),
        nullable=False,
        default="ACTIVE",
        server_default="ACTIVE",
        index=True,
    )
    created_at = Column(
        DateTime,
        nullable=False,
        server_default=func.now(),
    )
    updated_at = Column(
        DateTime,
        nullable=False,
        server_default=func.now(),
    )
    rotated_at = Column(DateTime)
    deleted_at = Column(DateTime)

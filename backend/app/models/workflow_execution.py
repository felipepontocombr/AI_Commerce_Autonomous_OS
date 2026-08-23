from sqlalchemy import Column
from sqlalchemy import DateTime
from sqlalchemy import Index
from sqlalchemy import Integer
from sqlalchemy import JSON
from sqlalchemy import String
from sqlalchemy import Text
from sqlalchemy import func

from app.database.connection import Base


class WorkflowExecutionModel(Base):
    __tablename__ = "workflow_execution_history"
    __table_args__ = (
        Index("uq_workflow_execution_run_id", "run_id", unique=True),
        Index(
            "uq_workflow_execution_idempotency_key",
            "idempotency_key",
            unique=True,
        ),
    )

    id = Column(Integer, primary_key=True)
    run_id = Column(String, nullable=False, index=True)
    idempotency_key = Column(String, index=True)
    request_hash = Column(String, nullable=False)
    sku = Column(String, nullable=False, index=True)
    product_version = Column(Integer)
    status = Column(String, nullable=False, index=True)
    current_stage = Column(String, nullable=False)
    request_payload = Column(JSON)
    result_payload = Column(JSON)
    error_message = Column(Text)
    created_at = Column(
        DateTime,
        nullable=False,
        index=True,
        server_default=func.now(),
    )
    updated_at = Column(
        DateTime,
        nullable=False,
        server_default=func.now(),
    )
    completed_at = Column(DateTime)

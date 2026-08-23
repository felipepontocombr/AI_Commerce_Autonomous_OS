from sqlalchemy import Column
from sqlalchemy import Integer
from sqlalchemy import String
from sqlalchemy import DateTime
from sqlalchemy import JSON
from sqlalchemy import Index

from app.database.connection import Base



class PublicationQueueModel(Base):

    __tablename__ = "publication_queue"
    __table_args__ = (
        Index(
            "uq_publication_queue_workflow_run_id",
            "workflow_run_id",
            unique=True,
        ),
    )


    id = Column(
        Integer,
        primary_key=True,
        index=True
    )


    sku = Column(
        String,
        nullable=False,
        index=True
    )


    title = Column(
        String,
        nullable=False
    )


    status = Column(
        String,
        default="scheduled"
    )


    priority = Column(
        Integer,
        default=5
    )


    queue_position = Column(
        Integer
    )


    delay_minutes = Column(
        Integer
    )


    scheduled_at = Column(
        DateTime
    )


    workflow_run_id = Column(
        String,
        index=True
    )


    product_version = Column(
        Integer
    )


    metadata_json = Column(
        JSON
    )
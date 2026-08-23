from sqlalchemy import Column
from sqlalchemy import Integer
from sqlalchemy import String
from sqlalchemy import DateTime
from sqlalchemy import JSON

from app.database.connection import Base



class PublicationExecutionModel(Base):

    __tablename__ = "publication_execution_history"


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


    marketplace = Column(
        String,
        nullable=False
    )


    status = Column(
        String,
        nullable=False
    )


    execution_time = Column(
        DateTime
    )


    workflow_run_id = Column(
        String,
        index=True
    )


    publication_queue_id = Column(
        Integer,
        index=True
    )


    product_version = Column(
        Integer
    )


    result_json = Column(
        JSON
    )
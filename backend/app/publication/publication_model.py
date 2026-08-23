from sqlalchemy import Column
from sqlalchemy import String
from sqlalchemy import Integer
from sqlalchemy import DateTime
from sqlalchemy import JSON

from app.database import Base



class PublicationQueueModel(Base):


    __tablename__ = "publication_queue"



    id = Column(
        Integer,
        primary_key=True,
        index=True
    )


    sku = Column(
        String,
        index=True
    )


    title = Column(
        String
    )


    status = Column(
        String
    )


    priority = Column(
        Integer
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


    metadata = Column(
        JSON
    )
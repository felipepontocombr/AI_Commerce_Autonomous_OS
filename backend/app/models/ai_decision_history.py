from sqlalchemy import Column
from sqlalchemy import Integer
from sqlalchemy import String
from sqlalchemy import JSON
from sqlalchemy import DateTime

from app.database.connection import Base



class AIDecisionHistoryModel(Base):


    __tablename__ = "ai_decision_history"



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



    decision_type = Column(

        String,

        nullable=False

    )



    source = Column(

        String,

        nullable=False

    )



    decision_data = Column(

        JSON

    )



    reason = Column(

        String

    )



    workflow_run_id = Column(

        String,

        index=True

    )



    product_version = Column(

        Integer

    )



    created_at = Column(

        DateTime

    )
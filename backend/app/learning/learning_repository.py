from app.database.connection import SessionLocal

from app.models.publication_execution import (
    PublicationExecutionModel
)


class LearningRepository:


    def history(self):

        db = SessionLocal()


        records = db.query(
            PublicationExecutionModel
        ).all()


        result = []


        for record in records:

            result.append({

                "sku":
                record.sku,

                "marketplace":
                record.marketplace,

                "status":
                record.status,

                "execution_time":
                record.execution_time.isoformat()
                if record.execution_time
                else None

            })


        db.close()


        return result
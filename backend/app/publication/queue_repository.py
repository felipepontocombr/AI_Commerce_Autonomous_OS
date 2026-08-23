from datetime import datetime

from app.database import SessionLocal

from app.publication.publication_model import PublicationQueueModel



class QueueRepository:



    def create(
        self,
        item
    ):


        db = SessionLocal()


        record = PublicationQueueModel(

            sku=item.get(
                "sku"
            ),

            title=item.get(
                "title"
            ),

            status=item.get(
                "status"
            ),

            priority=item.get(
                "priority"
            ),

            queue_position=item.get(
                "queue_position"
            ),

            delay_minutes=item.get(
                "delay_minutes"
            ),

            scheduled_at=datetime.fromisoformat(
                item.get(
                    "scheduled_at"
                )
            ),

            metadata=item

        )


        db.add(
            record
        )


        db.commit()

        db.refresh(
            record
        )


        db.close()


        return record



    def pending(self):


        db = SessionLocal()


        items = db.query(
            PublicationQueueModel
        ).filter(

            PublicationQueueModel.status.in_(
                [
                    "scheduled",
                    "waiting_schedule"
                ]
            )

        ).all()


        db.close()


        return items



    def update_status(
        self,
        sku,
        status
    ):


        db = SessionLocal()


        item = db.query(
            PublicationQueueModel
        ).filter(
            PublicationQueueModel.sku == sku
        ).first()



        if item:

            item.status = status

            db.commit()



        db.close()


        return item
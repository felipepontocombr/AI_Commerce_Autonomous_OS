from datetime import datetime



class PublicationScheduler:


    def __init__(self):

        self.schedule = []



    def add(
        self,
        item
    ):


        self.schedule.append(
            item
        )


        return item



    def list(self):

        return self.schedule



    def next_pending(self):


        pending = [

            item

            for item in self.schedule

            if item["status"] == "scheduled"

        ]


        if not pending:

            return None


        return sorted(

            pending,

            key=lambda x:x["scheduled_at"]

        )[0]
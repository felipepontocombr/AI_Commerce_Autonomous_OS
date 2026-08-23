class PublicationQueueService:


    def __init__(self):

        self.queue = []



    def add(
        self,
        item
    ):


        self.queue.append(
            item
        )


        return item



    def get_pending(self):


        return [

            item

            for item in self.queue

            if item.get(
                "status"
            )
            in [

                "scheduled",

                "waiting_schedule"

            ]

        ]



    def update_status(
        self,
        sku,
        status
    ):


        for item in self.queue:


            if item.get(
                "sku"
            ) == sku:


                item["status"] = status


                return item



        return None



    def history(self):

        return self.queue
from datetime import datetime



class PublicationMonitor:



    def check(
        self,
        publication_result
    ):


        if publication_result.get(
            "status"
        ) == "published":


            return {


                "state":
                "completed",


                "checked_at":
                datetime.utcnow().isoformat()

            }



        if publication_result.get(
            "status"
        ) == "waiting_schedule":


            return {


                "state":
                "waiting",


                "checked_at":
                datetime.utcnow().isoformat()

            }



        return {


            "state":
            "failed",


            "checked_at":
            datetime.utcnow().isoformat()

        }
from datetime import datetime



class PublicationOrchestrator:


    def __init__(self):

        self.executions = []



    def execute(
        self,
        product,
        marketplace
    ):


        execution = {


            "sku":
            product.get("sku"),


            "marketplace":
            marketplace,


            "steps": [],


            "status":
            "started",


            "created_at":
            datetime.utcnow().isoformat()

        }


        execution["steps"].append(
            {
                "step":
                "compliance",

                "status":
                "approved"
            }
        )


        execution["steps"].append(
            {
                "step":
                "security",

                "status":
                "approved"
            }
        )


        execution["steps"].append(
            {
                "step":
                "queue",

                "status":
                "scheduled"
            }
        )


        execution["status"] = "ready"


        self.executions.append(
            execution
        )


        return execution



    def history(self):

        return self.executions
from datetime import datetime



class ResultLearningEngine:


    def __init__(self):

        self.results = []



    def register_result(
        self,
        sku,
        result
    ):


        learning = {


            "sku":
            sku,


            "result":
            result,


            "created_at":
            datetime.utcnow().isoformat()


        }


        self.results.append(
            learning
        )


        return learning



    def history(self):

        return self.results
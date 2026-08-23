from datetime import datetime



class DecisionLoopEngine:


    def __init__(self):

        self.executions = []



    def run(
        self,
        product
    ):


        decision = {


            "sku":
            product.get("sku"),


            "analysis":

            [
                {
                    "agent":
                    "product",

                    "decision":
                    "Produto aprovado"
                },


                {
                    "agent":
                    "marketing",

                    "decision":
                    "Criar anúncio otimizado"
                },


                {
                    "agent":
                    "security",

                    "decision":
                    "Publicação segura"
                }

            ],


            "status":
            "approved",


            "created_at":
            datetime.utcnow().isoformat()

        }


        self.executions.append(
            decision
        )


        return decision



    def history(self):

        return self.executions
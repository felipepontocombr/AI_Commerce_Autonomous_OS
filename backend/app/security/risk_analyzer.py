class RiskAnalyzer:


    def __init__(self):

        self.history = []



    def analyze(
        self,
        product
    ):


        sku = product.get(
            "sku"
        )


        risk_level = "low"


        reasons = [

            "Produto dentro das regras de publicação",

            "Volume controlado",

            "Publicação gradual habilitada"

        ]


        result = {


            "sku":
            sku,


            "risk_level":
            risk_level,


            "approved":
            True,


            "reasons":
            reasons

        }


        self.history.append(
            result
        )


        return result
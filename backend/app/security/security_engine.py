from datetime import datetime

from app.security.risk_analyzer import RiskAnalyzer

from app.security.delay_policy import DelayPolicy



risk_analyzer = RiskAnalyzer()

delay_policy = DelayPolicy()



class SecurityEngine:


    def __init__(self):

        self.validations = []



    def validate(
        self,
        product
    ):


        risk = risk_analyzer.analyze(
            product
        )


        delay = delay_policy.calculate_delay()



        result = {


            "sku":
            product.get(
                "sku"
            ),


            "approved":
            risk.get(
                "approved"
            ),


            "risk_level":
            risk.get(
                "risk_level"
            ),


            "publication_delay":

            {


                "delay_minutes":
                delay

            },


            "reasons":
            risk.get(
                "reasons"
            ),


            "validated_at":
            datetime.utcnow().isoformat()

        }


        self.validations.append(
            result
        )


        return result



    def history(self):

        return self.validations
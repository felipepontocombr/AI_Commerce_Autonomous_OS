from datetime import datetime

from app.marketplaces.marketplace_router import MarketplaceRouter


marketplace_router = MarketplaceRouter()


class PublisherEngine:


    def __init__(self):

        self.executions = []



    def publish(
        self,
        product,
        marketplace_order
    ):


        results = []


        for marketplace in marketplace_order:


            result = marketplace_router.publish(
                marketplace,
                product
            )


            results.append(
                result
            )


            if result.get("status") == "success":

                break



        execution = {


            "sku":
            product.get("sku"),


            "results":
            results,


            "status":
            "published"
            if any(
                r.get("status") == "success"
                for r in results
            )
            else
            "failed",


            "executed_at":
            datetime.utcnow().isoformat()

        }


        self.executions.append(
            execution
        )


        return execution



    def history(self):

        return self.executions
from app.marketplaces.base_adapter import (
    MarketplaceAdapter
)



class AmazonAdapter(
    MarketplaceAdapter
):


    def publish_product(
        self,
        product
    ):


        return {

            "marketplace":
            "amazon",

            "status":
            "simulated_publication",

            "product":
            product

        }



    def update_product(
        self,
        product_id,
        data
    ):


        return {

            "marketplace":
            "amazon",

            "status":
            "simulated_update"

        }



    def remove_product(
        self,
        product_id
    ):


        return {

            "marketplace":
            "amazon",

            "status":
            "simulated_removal"

        }
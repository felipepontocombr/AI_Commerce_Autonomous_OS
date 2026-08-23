from app.marketplaces.base_adapter import (
    MarketplaceAdapter
)



class ShopifyAdapter(
    MarketplaceAdapter
):


    def publish_product(
        self,
        product
    ):


        return {

            "marketplace":
            "shopify",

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
            "shopify",

            "status":
            "simulated_update"

        }



    def remove_product(
        self,
        product_id
    ):


        return {

            "marketplace":
            "shopify",

            "status":
            "simulated_removal"

        }
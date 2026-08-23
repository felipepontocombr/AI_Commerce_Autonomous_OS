from app.marketplaces.base_adapter import (
    MarketplaceAdapter
)



class ShopeeAdapter(
    MarketplaceAdapter
):


    def publish_product(
        self,
        product
    ):


        return {

            "marketplace":
            "shopee",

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
            "shopee",

            "status":
            "simulated_update",

            "id":
            product_id

        }



    def remove_product(
        self,
        product_id
    ):


        return {

            "marketplace":
            "shopee",

            "status":
            "simulated_removal",

            "id":
            product_id

        }
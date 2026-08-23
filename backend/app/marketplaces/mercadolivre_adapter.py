from app.marketplaces.base_adapter import (
    MarketplaceAdapter
)



class MercadoLivreAdapter(
    MarketplaceAdapter
):


    def publish_product(
        self,
        product
    ):


        return {

            "marketplace":
            "mercado_livre",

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
            "mercado_livre",

            "status":
            "simulated_update"

        }



    def remove_product(
        self,
        product_id
    ):


        return {

            "marketplace":
            "mercado_livre",

            "status":
            "simulated_removal"

        }
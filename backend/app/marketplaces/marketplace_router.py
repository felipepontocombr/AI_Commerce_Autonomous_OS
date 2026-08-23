from app.marketplaces.shopee_adapter import ShopeeAdapter
from app.marketplaces.mercadolivre_adapter import MercadoLivreAdapter
from app.marketplaces.amazon_adapter import AmazonAdapter
from app.marketplaces.shopify_adapter import ShopifyAdapter
from app.marketplaces.tiktok_adapter import TikTokAdapter



class MarketplaceRouter:


    def __init__(self):


        self.adapters = {


            "tiktok_shop":
            TikTokAdapter(),


            "shopee":
            ShopeeAdapter(),


            "mercado_livre":
            MercadoLivreAdapter(),


            "amazon":
            AmazonAdapter(),


            "shopify":
            ShopifyAdapter()


        }



    def get_adapter(
        self,
        marketplace
    ):


        adapter = self.adapters.get(
            marketplace
        )


        if not adapter:


            raise ValueError(

                f"Marketplace não suportado: {marketplace}"

            )


        return adapter



    def publish(
        self,
        marketplace,
        product
    ):


        adapter = self.get_adapter(
            marketplace
        )


        return adapter.publish_product(
            product
        )



    def update(
        self,
        marketplace,
        product_id,
        data
    ):


        adapter = self.get_adapter(
            marketplace
        )


        return adapter.update_product(
            product_id,
            data
        )



    def remove(
        self,
        marketplace,
        product_id
    ):


        adapter = self.get_adapter(
            marketplace
        )


        return adapter.remove_product(
            product_id
        )
from datetime import datetime



class TikTokAdapter:


    def publish_product(
        self,
        product
    ):


        return {

            "marketplace":
            "tiktok_shop",


            "status":
            "success",


            "publication_id":
            f"TIKTOK-{product.get('sku')}",


            "product":
            product,


            "published_at":
            datetime.utcnow().isoformat()

        }



    def update_product(
        self,
        product_id,
        data
    ):

        return {

            "marketplace":
            "tiktok_shop",

            "status":
            "updated",

            "product_id":
            product_id

        }



    def remove_product(
        self,
        product_id
    ):

        return {

            "marketplace":
            "tiktok_shop",

            "status":
            "removed",

            "product_id":
            product_id

        }
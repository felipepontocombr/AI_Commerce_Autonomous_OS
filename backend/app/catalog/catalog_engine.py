from datetime import datetime


class CatalogEngine:


    def __init__(self):

        self.catalog = []



    def normalize_name(
        self,
        name
    ):

        replacements = {

            "CAM":
            "Camiseta",

            "AZ":
            "Azul",

            "M":
            "Masculina"

        }


        normalized = name


        for key,value in replacements.items():

            normalized = normalized.replace(
                key,
                value
            )


        return normalized.strip()



    def process_product(
        self,
        product_data
    ):


        normalized_name = self.normalize_name(
            product_data.get("name")
        )


        category = product_data.get(
            "category"
        )


        if not category:

            category = "Moda Masculina"



        product = {


            "sku":
            product_data.get("sku"),


            "original_name":
            product_data.get("name"),


            "name":
            normalized_name,


            "category":
            category,


            "price":
            product_data.get("price"),


            "ai_status":
            "optimized",


            "processed_at":
            datetime.utcnow().isoformat()


        }


        self.catalog.append(product)


        return product



    def list_catalog(self):

        return self.catalog
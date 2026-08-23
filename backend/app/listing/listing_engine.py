from datetime import datetime



class ListingEngine:


    def __init__(self):

        self.listings = []



    def generate_listing(
        self,
        product
    ):


        title = (
            product["name"]
            +
            " Premium"
        )


        description = (
            "Produto de alta qualidade. "
            "Excelente opção para quem busca "
            "conforto, qualidade e praticidade."
        )


        keywords = [

            product["name"],

            product["category"],

            "oferta",

            "promoção"

        ]



        listing = {


            "sku":
            product["sku"],


            "title":
            title,


            "description":
            description,


            "keywords":
            keywords,


            "status":
            "ready_to_publish",


            "created_at":
            datetime.utcnow().isoformat()

        }


        self.listings.append(
            listing
        )


        return listing



    def list_listings(self):

        return self.listings
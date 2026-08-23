from app.listing.listing_engine import ListingEngine


engine = ListingEngine()



def generate_listing(
    sku,
    name,
    category,
    price
):


    product = {

        "sku": sku,

        "name": name,

        "category": category,

        "price": price

    }


    return engine.generate_listing(
        product
    )



def list_listings():

    return engine.list_listings()
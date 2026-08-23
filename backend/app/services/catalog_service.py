from app.catalog.catalog_engine import CatalogEngine


engine = CatalogEngine()



def process_catalog_product(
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


    return engine.process_product(
        product
    )



def list_catalog():

    return engine.list_catalog()
from app.products.product_engine import ProductEngine


engine = ProductEngine()


def create_product(sku, name, category, brand, cost, price, stock):
    return engine.create_product(
        sku,
        name,
        category,
        brand,
        cost,
        price,
        stock,
    )


def get_product(sku):
    return engine.get_product(sku)


def list_products(limit=1000):
    return engine.list_products(limit=limit)

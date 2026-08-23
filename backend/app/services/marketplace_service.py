from app.marketplaces.marketplace_router import MarketplaceRouter


router = MarketplaceRouter()


def publish_product(
    marketplace,
    product
):

    return router.publish(
        marketplace,
        product
    )


def update_product(
    marketplace,
    product_id,
    data
):

    return router.update(
        marketplace,
        product_id,
        data
    )


def remove_product(
    marketplace,
    product_id
):

    return router.remove(
        marketplace,
        product_id
    )
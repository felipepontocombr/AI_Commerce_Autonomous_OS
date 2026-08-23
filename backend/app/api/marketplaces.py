from fastapi import APIRouter, HTTPException

from app.schemas.marketplace_schema import (
    MarketplacePublish,
    MarketplaceUpdate,
    MarketplaceRemove
)

from app.services.marketplace_service import (
    publish_product,
    update_product,
    remove_product
)


router = APIRouter()


@router.post("/marketplaces/publish")
def publish(
    data: MarketplacePublish
):

    try:

        return publish_product(
            data.marketplace,
            data.product
        )

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


@router.put("/marketplaces/update")
def update(
    data: MarketplaceUpdate
):

    try:

        return update_product(
            data.marketplace,
            data.product_id,
            data.data
        )

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


@router.delete("/marketplaces/remove")
def remove(
    data: MarketplaceRemove
):

    try:

        return remove_product(
            data.marketplace,
            data.product_id
        )

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )
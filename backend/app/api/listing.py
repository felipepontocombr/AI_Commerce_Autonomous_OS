from fastapi import APIRouter


from app.schemas.listing_schema import (
    ListingCreate
)


from app.services.listing_service import (
    generate_listing,
    list_listings
)


router = APIRouter()



@router.post("/listing/generate")
def create_listing(
    data: ListingCreate
):

    return generate_listing(
        data.sku,
        data.name,
        data.category,
        data.price
    )



@router.get("/listing")
def listings():

    return {

        "listings":
        list_listings()

    }
from fastapi import APIRouter


from app.schemas.catalog_schema import (
    CatalogProductCreate
)


from app.services.catalog_service import (
    process_catalog_product,
    list_catalog
)


router = APIRouter()



@router.post("/catalog/import")
def import_product(
    data: CatalogProductCreate
):

    return process_catalog_product(
        data.sku,
        data.name,
        data.category,
        data.price
    )



@router.get("/catalog")
def catalog():

    return {

        "catalog":
        list_catalog()

    }
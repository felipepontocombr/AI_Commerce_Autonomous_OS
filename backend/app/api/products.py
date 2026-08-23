from fastapi import APIRouter
from fastapi import HTTPException
from fastapi import Query

from app.schemas.product_schema import ProductCreate
from app.services.product_service import create_product
from app.services.product_service import get_product
from app.services.product_service import list_products
from app.tenancy.rbac import Permission, enforce_current_permission


router = APIRouter(tags=["Products"])


@router.post("/products")
def create(data: ProductCreate):
    enforce_current_permission(Permission.PRODUCTS_WRITE)
    try:
        return create_product(
            data.sku,
            data.name,
            data.category,
            data.brand,
            data.cost,
            data.price,
            data.stock,
        )
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@router.get("/products")
def products(limit: int = Query(default=1000, ge=1, le=5000)):
    enforce_current_permission(Permission.PRODUCTS_READ)
    data = list_products(limit=limit)
    return {"total": len(data), "products": data}


@router.get("/products/{sku}")
def product(sku: str):
    enforce_current_permission(Permission.PRODUCTS_READ)
    data = get_product(sku)
    if data is None:
        raise HTTPException(status_code=404, detail="Produto não encontrado")
    return data

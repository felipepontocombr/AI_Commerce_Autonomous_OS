from pydantic import BaseModel


class CatalogProductCreate(BaseModel):

    sku: str

    name: str

    category: str = ""

    price: float
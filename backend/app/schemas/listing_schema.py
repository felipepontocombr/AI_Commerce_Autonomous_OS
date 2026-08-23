from pydantic import BaseModel


class ListingCreate(BaseModel):

    sku: str

    name: str

    category: str

    price: float
from pydantic import BaseModel
from pydantic import Field


class ProductCreate(BaseModel):
    sku: str = Field(min_length=1, max_length=255)
    name: str = Field(min_length=1, max_length=500)
    category: str = Field(min_length=1, max_length=255)
    brand: str = Field(default="Generic", min_length=1, max_length=255)
    cost: float = Field(ge=0)
    price: float = Field(gt=0)
    stock: int = Field(ge=0)

from typing import Any
from pydantic import BaseModel


class MarketplacePublish(BaseModel):

    marketplace: str

    product: dict[str, Any]


class MarketplaceUpdate(BaseModel):

    marketplace: str

    product_id: str

    data: dict[str, Any]


class MarketplaceRemove(BaseModel):

    marketplace: str

    product_id: str
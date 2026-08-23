from typing import Optional

from pydantic import BaseModel
from pydantic import Field


class CreativePerformanceCreate(BaseModel):

    sku: str = Field(min_length=1)
    marketplace: str = Field(min_length=1)
    creative_type: str = Field(min_length=1)
    hook: str = Field(min_length=1)
    views: int = Field(default=0, ge=0)
    clicks: int = Field(default=0, ge=0)
    sales: int = Field(default=0, ge=0)
    conversion_rate: Optional[float] = Field(
        default=None,
        ge=0,
        le=100,
    )

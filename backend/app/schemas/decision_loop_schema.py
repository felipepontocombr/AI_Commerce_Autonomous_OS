from typing import Any

from pydantic import BaseModel



class DecisionLoopRequest(BaseModel):

    product: dict[str, Any]



class StrategyRequest(BaseModel):

    analysis: dict[str, Any]



class LearningRequest(BaseModel):

    sku: str

    result: dict[str, Any]
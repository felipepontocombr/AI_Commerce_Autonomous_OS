from typing import Any

from pydantic import BaseModel


class PublicationExecution(BaseModel):

    product: dict[str, Any]

    marketplace: str
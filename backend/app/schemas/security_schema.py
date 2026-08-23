from pydantic import BaseModel


class SecurityCheck(BaseModel):

    sku: str

    marketplace: str = "default"
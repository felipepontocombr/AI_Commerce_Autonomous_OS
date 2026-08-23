from pydantic import BaseModel


class ComplianceCheck(BaseModel):

    sku: str

    title: str

    description: str

    keywords: list[str]
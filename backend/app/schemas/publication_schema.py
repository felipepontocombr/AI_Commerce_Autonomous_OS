from pydantic import BaseModel



class PublicationCreate(BaseModel):

    sku: str

    title: str

    priority: int = 5
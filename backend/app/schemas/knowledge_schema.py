from pydantic import BaseModel


class KnowledgeCreate(BaseModel):
    category: str
    title: str
    content: str
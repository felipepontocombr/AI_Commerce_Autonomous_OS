from pydantic import BaseModel


class MemoryCreate(BaseModel):
    agent: str
    type: str
    content: str
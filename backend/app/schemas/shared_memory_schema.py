from pydantic import BaseModel


class SharedMemoryCreate(BaseModel):

    agent: str

    category: str

    content: str
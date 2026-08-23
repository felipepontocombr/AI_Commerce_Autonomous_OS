from pydantic import BaseModel
from typing import List


class CollaborationRequest(BaseModel):

    task: str

    agents: List[str]
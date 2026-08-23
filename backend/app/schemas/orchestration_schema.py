from pydantic import BaseModel


class OrchestrationRequest(BaseModel):

    request: str

    agent: str = "CEO Agent"
from pydantic import BaseModel


class DecisionCreate(BaseModel):

    agent: str

    problem: str

    context: str
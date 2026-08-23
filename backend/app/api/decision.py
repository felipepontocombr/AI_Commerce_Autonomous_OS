from fastapi import APIRouter

from app.schemas.decision_schema import DecisionCreate

from app.services.decision_service import (
    create_decision,
    get_decisions
)


router = APIRouter()


@router.post("/decision")
def make_decision(
    data: DecisionCreate
):

    return create_decision(
        data.agent,
        data.problem,
        data.context
    )


@router.get("/decision")
def list_decisions():

    return {
        "decisions":
        get_decisions()
    }
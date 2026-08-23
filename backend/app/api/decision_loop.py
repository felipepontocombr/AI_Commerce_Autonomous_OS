from fastapi import APIRouter


from app.schemas.decision_loop_schema import (
    DecisionLoopRequest,
    StrategyRequest,
    LearningRequest
)


from app.services.decision_loop_service import (
    run_decision_loop,
    create_strategy,
    register_learning,
    decision_history
)


router = APIRouter()



@router.post("/decision-loop/run")
def run(
    data: DecisionLoopRequest
):

    return run_decision_loop(
        data.product
    )



@router.post("/decision-loop/strategy")
def strategy(
    data: StrategyRequest
):

    return create_strategy(
        data.analysis
    )



@router.post("/decision-loop/learning")
def learning(
    data: LearningRequest
):

    return register_learning(

        data.sku,

        data.result

    )



@router.get("/decision-loop/history")
def history():

    return {

        "history":
        decision_history()

    }
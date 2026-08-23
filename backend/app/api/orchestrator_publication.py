from fastapi import APIRouter


from app.schemas.orchestrator_schema import (
    PublicationExecution
)


from app.services.orchestrator_service import (
    execute_publication,
    execution_history
)


router = APIRouter()



@router.post("/orchestrator/execute")
def execute(
    data: PublicationExecution
):

    return execute_publication(
        data.product,
        data.marketplace
    )



@router.get("/orchestrator")
def history():

    return {

        "executions":
        execution_history()

    }
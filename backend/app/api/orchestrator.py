from fastapi import APIRouter


from app.schemas.orchestration_schema import (
    OrchestrationRequest
)


from app.services.orchestration_service import (
    process_request,
    get_history
)



router = APIRouter()



@router.post("/orchestrate")
def orchestrate(
    data: OrchestrationRequest
):

    return process_request(
        data.request,
        data.agent
    )



@router.get("/orchestrate")
def history():

    return {
        "executions":
        get_history()
    }
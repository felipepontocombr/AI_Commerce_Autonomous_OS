from fastapi import APIRouter


from app.schemas.collaboration_schema import (
    CollaborationRequest
)


from app.services.collaboration_service import (
    execute_collaboration,
    collaboration_history
)


router = APIRouter()



@router.post("/collaboration")
def collaborate(
    data: CollaborationRequest
):

    return execute_collaboration(
        data.task,
        data.agents
    )



@router.get("/collaboration")
def history():

    return {
        "sessions":
        collaboration_history()
    }
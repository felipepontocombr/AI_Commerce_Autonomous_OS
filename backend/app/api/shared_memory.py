from fastapi import APIRouter


from app.schemas.shared_memory_schema import (
    SharedMemoryCreate
)


from app.services.shared_memory_service import (
    save_shared_memory,
    get_shared_memory
)


router = APIRouter()



@router.post("/shared-memory")
def create_memory(
    data: SharedMemoryCreate
):

    return save_shared_memory(
        data.agent,
        data.category,
        data.content
    )



@router.get("/shared-memory")
def list_memory(
    category: str = None
):

    return {

        "memories":
        get_shared_memory(category)

    }
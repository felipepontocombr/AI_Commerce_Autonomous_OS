from fastapi import APIRouter

from app.schemas.memory_schema import MemoryCreate

from app.services.memory_service import (
    save_memory,
    get_agent_memory
)


router = APIRouter()


@router.post("/memory")
def create_memory(data: MemoryCreate):

    return save_memory(
        data.agent,
        data.type,
        data.content
    )


@router.get("/memory/{agent}")
def read_memory(agent: str):

    return {
        "agent": agent,
        "memories": get_agent_memory(agent)
    }
from fastapi import APIRouter

from app.schemas.knowledge_schema import KnowledgeCreate

from app.services.knowledge_service import (
    save_knowledge,
    search_knowledge
)


router = APIRouter()


@router.post("/knowledge")
def create_knowledge(data: KnowledgeCreate):

    return save_knowledge(
        data.category,
        data.title,
        data.content
    )


@router.get("/knowledge")
def list_knowledge(
    category: str = None
):

    return {
        "knowledge":
            search_knowledge(category)
    }
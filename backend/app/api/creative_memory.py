from fastapi import APIRouter
from fastapi import HTTPException
from fastapi import Query

from app.schemas.creative_memory_schema import (
    CreativePerformanceCreate,
)
from app.services.creative_memory_service import (
    CreativeMemoryService,
)


router = APIRouter(
    prefix="/creative-memory",
    tags=["Creative Memory"],
)


service = CreativeMemoryService()


@router.post("/performance")
def register_performance(
    performance: CreativePerformanceCreate,
):

    try:
        performance_data = (
            performance.model_dump()
            if hasattr(performance, "model_dump")
            else performance.dict()
        )

        record = service.register_performance(
            performance_data
        )
    except ValueError as error:
        raise HTTPException(
            status_code=422,
            detail=str(error),
        ) from error

    return {
        "status": "success",
        "message": "Performance criativa registrada",
        "data": record,
        "learning": service.analyze(
            sku=record.get("sku")
        ),
    }


@router.get("/history")
def history(
    sku: str | None = None,
    marketplace: str | None = None,
    creative_type: str | None = None,
    limit: int = Query(default=500, ge=1, le=5000),
):

    data = service.history(
        sku=sku,
        marketplace=marketplace,
        creative_type=creative_type,
        limit=limit,
    )

    return {
        "status": "success",
        "total": len(data),
        "data": data,
    }


@router.get("/learning")
def learning(sku: str | None = None):

    return {
        "status": "success",
        "learning": service.analyze(sku=sku),
    }


@router.get("/recommendation/{sku}")
def recommendation(sku: str):

    return {
        "status": "success",
        "sku": sku,
        "recommendation": service.strategy_feedback(
            sku=sku
        ),
    }

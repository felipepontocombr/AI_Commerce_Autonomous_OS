from fastapi import APIRouter
from fastapi import Body
from fastapi import HTTPException
from fastapi import Query
from fastapi.responses import JSONResponse

from app.collectors.mock_performance_collector import MockPerformanceCollector
from app.schemas.performance_ingestion_schema import (
    MockPerformanceCollectorRequest,
)
from app.schemas.performance_ingestion_schema import (
    PerformanceIngestionBatchCreate,
)
from app.services.performance_ingestion_service import (
    PerformanceIngestionService,
)


router = APIRouter(
    prefix="/performance-ingestion",
    tags=["Performance Ingestion"],
)
service = PerformanceIngestionService()
collector = MockPerformanceCollector()


def _dump(model):
    return model.model_dump(mode="json")


def _response(result):
    if result["mode"] == "rejected":
        return JSONResponse(status_code=422, content=result)
    return result


@router.post("/events")
def ingest_event(event: dict = Body(...)):
    # Raw payload is intentional: schema failures are persisted as REJECTED
    # ingestion attempts instead of disappearing in FastAPI validation.
    return _response(service.ingest(event))


@router.post("/batch")
def ingest_batch(batch: PerformanceIngestionBatchCreate):
    return service.ingest_batch(batch.events)


@router.post("/mock-collector")
def collect_mock(request: MockPerformanceCollectorRequest):
    event = collector.build_event(_dump(request))
    return _response(service.ingest(event))


@router.get("/history")
def history(
    status: str | None = None,
    sku: str | None = None,
    marketplace: str | None = None,
    source: str | None = None,
    workflow_run_id: str | None = None,
    limit: int = Query(default=500, ge=1, le=5000),
):
    data = service.history(
        status=status.upper() if status else None,
        sku=sku,
        marketplace=marketplace.lower() if marketplace else None,
        source=source.lower() if source else None,
        workflow_run_id=workflow_run_id,
        limit=limit,
    )
    return {"status": "success", "total": len(data), "data": data}


@router.get("/summary")
def summary():
    return {"status": "success", "data": service.summary()}


@router.get("/{ingestion_id}")
def get_ingestion(ingestion_id: str):
    record = service.get(ingestion_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Ingestion não encontrada")
    return {"status": "success", "data": record}

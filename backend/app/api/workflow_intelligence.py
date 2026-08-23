from fastapi import APIRouter
from fastapi import Header
from fastapi import HTTPException
from fastapi import Query

from app.services.workflow_execution_service import IdempotencyConflictError
from app.services.workflow_execution_service import WorkflowAlreadyRunningError
from app.services.workflow_intelligence_service import (
    WorkflowIntelligenceService,
)
from app.services.workflow_intelligence_service import (
    workflow_execution_service,
)


router = APIRouter(tags=["Intelligent Workflow"])
service = WorkflowIntelligenceService()


@router.post("/workflow/intelligent-run")
def intelligent_run(
    product: dict,
    x_idempotency_key: str | None = Header(
        default=None,
        alias="X-Idempotency-Key",
    ),
):
    try:
        return service.execute(
            product,
            idempotency_key=x_idempotency_key,
        )
    except (IdempotencyConflictError, WorkflowAlreadyRunningError) as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@router.get("/workflow-executions")
def workflow_executions(
    sku: str | None = None,
    status: str | None = None,
    limit: int = Query(default=500, ge=1, le=5000),
):
    data = workflow_execution_service.history(
        sku=sku,
        status=status,
        limit=limit,
    )
    return {"status": "success", "total": len(data), "data": data}


@router.get("/workflow-executions/{run_id}")
def workflow_execution(run_id: str):
    data = workflow_execution_service.get(run_id)
    if data is None:
        raise HTTPException(status_code=404, detail="Execução não encontrada")
    return {"status": "success", "data": data}

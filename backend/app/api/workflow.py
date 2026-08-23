from fastapi import APIRouter

from app.workflow.workflow_engine import WorkflowEngine


router = APIRouter()


engine = WorkflowEngine()



@router.post("/workflow/start")
def start_workflow(
    product: dict
):

    return engine.execute(
        product
    )



@router.post("/workflow/advance")
def advance_workflow(
    data: dict
):

    return engine.next(

        data.get("sku"),

        data.get("stage")

    )



@router.get("/workflow/{sku}")
def workflow_status(
    sku: str
):

    return engine.status(
        sku
    )
from fastapi import APIRouter


from app.schemas.publication_schema import (
    PublicationCreate
)


from app.tenancy.rbac import Permission, enforce_current_permission

from app.services.publication_service import (
    enqueue_product,
    process_queue,
    queue_history
)


router = APIRouter()



@router.post("/publication/queue")
def add_product(
    data: PublicationCreate
):

    enforce_current_permission(Permission.PUBLICATION_MANAGE)
    return enqueue_product(
        data.sku,
        data.title,
        data.priority
    )



@router.post("/publication/process")
def process():

    enforce_current_permission(Permission.PUBLICATION_MANAGE)
    return process_queue()



@router.get("/publication")
def history():

    enforce_current_permission(Permission.PUBLICATION_READ)
    return {

        "queue":
        queue_history()

    }
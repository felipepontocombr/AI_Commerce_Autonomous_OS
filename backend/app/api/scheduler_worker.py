from fastapi import APIRouter

from app.workers.scheduler_worker import SchedulerWorker
from app.tenancy.rbac import Permission, enforce_current_permission


router = APIRouter(
    prefix="/scheduler-worker",
    tags=["Scheduler Worker"]
)


worker = SchedulerWorker()



@router.post("/process")
def process_scheduler():


    enforce_current_permission(Permission.SCHEDULER_MANAGE)
    return worker.process()
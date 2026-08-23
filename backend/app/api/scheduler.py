from fastapi import APIRouter


from app.tenancy.rbac import Permission, enforce_current_permission

from app.publication.scheduler_service import (
    SchedulerService
)



router = APIRouter()



service = SchedulerService()



@router.post(
    "/scheduler/run"
)
def run_scheduler():


    enforce_current_permission(Permission.SCHEDULER_MANAGE)
    return service.run_once()



@router.get(
    "/scheduler/health"
)
def scheduler_health():


    enforce_current_permission(Permission.ORG_READ)
    return service.health()
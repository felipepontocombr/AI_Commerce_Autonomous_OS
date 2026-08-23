from contextlib import asynccontextmanager

from fastapi import Depends
from fastapi import FastAPI

from app.api.agents import router as agents_router
from app.api.agents_brain import router as agents_brain_router
from app.api.auth import router as auth_router
from app.api.catalog import router as catalog_router
from app.api.collaboration import router as collaboration_router
from app.api.compliance import router as compliance_router
from app.api.creative_memory import router as creative_memory_router
from app.api.decision import router as decision_router
from app.api.decision_loop import router as decision_loop_router
from app.api.knowledge import router as knowledge_router
from app.api.learning import router as learning_router
from app.api.listing import router as listing_router
from app.api.marketplaces import router as marketplaces_router
from app.api.marketplace_connectors import router as marketplace_connectors_router
from app.api.marketplace_oauth import router as marketplace_oauth_router
from app.api.memory import router as memory_router
from app.api.orchestrator import router as orchestrator_router
from app.api.orchestrator_publication import (
    router as orchestrator_publication_router,
)
from app.api.performance_ingestion import router as performance_ingestion_router
from app.api.products import router as products_router
from app.api.publication import router as publication_router
from app.api.scheduler import router as scheduler_router
from app.api.scheduler_worker import router as scheduler_worker_router
from app.api.security import router as security_router
from app.api.shared_memory import router as shared_memory_router
from app.api.workflow import router as workflow_router
from app.api.workflow_intelligence import router as workflow_intelligence_router
from app.database.init_db import create_tables
from app.tenancy.dependencies import tenant_request_scope


@asynccontextmanager
async def lifespan(_app: FastAPI):
    create_tables()
    yield


app = FastAPI(
    title="AI Commerce Autonomous OS",
    version="0.1.11",
    lifespan=lifespan,
)

app.include_router(agents_router, dependencies=[Depends(tenant_request_scope)])
app.include_router(auth_router)
app.include_router(memory_router, dependencies=[Depends(tenant_request_scope)])
app.include_router(knowledge_router, dependencies=[Depends(tenant_request_scope)])
app.include_router(decision_router, dependencies=[Depends(tenant_request_scope)])
app.include_router(orchestrator_router, dependencies=[Depends(tenant_request_scope)])
app.include_router(collaboration_router, dependencies=[Depends(tenant_request_scope)])
app.include_router(shared_memory_router, dependencies=[Depends(tenant_request_scope)])
app.include_router(products_router, dependencies=[Depends(tenant_request_scope)])
app.include_router(catalog_router, dependencies=[Depends(tenant_request_scope)])
app.include_router(listing_router, dependencies=[Depends(tenant_request_scope)])
app.include_router(compliance_router, dependencies=[Depends(tenant_request_scope)])
app.include_router(publication_router, dependencies=[Depends(tenant_request_scope)])
app.include_router(security_router, dependencies=[Depends(tenant_request_scope)])
app.include_router(marketplaces_router, dependencies=[Depends(tenant_request_scope)])
app.include_router(marketplace_connectors_router, dependencies=[Depends(tenant_request_scope)])
app.include_router(marketplace_oauth_router)
app.include_router(orchestrator_publication_router, dependencies=[Depends(tenant_request_scope)])
app.include_router(agents_brain_router, dependencies=[Depends(tenant_request_scope)])
app.include_router(decision_loop_router, dependencies=[Depends(tenant_request_scope)])
app.include_router(workflow_router, dependencies=[Depends(tenant_request_scope)])
app.include_router(workflow_intelligence_router, dependencies=[Depends(tenant_request_scope)])
app.include_router(scheduler_router, dependencies=[Depends(tenant_request_scope)])
app.include_router(scheduler_worker_router, dependencies=[Depends(tenant_request_scope)])
app.include_router(learning_router, dependencies=[Depends(tenant_request_scope)])
app.include_router(creative_memory_router, dependencies=[Depends(tenant_request_scope)])
app.include_router(performance_ingestion_router, dependencies=[Depends(tenant_request_scope)])


@app.get("/")
def home():
    return {
        "system": "AI Commerce Autonomous Universal Intelligence OS",
        "status": "running",
        "module": "AI Agent Core Engine",
        "sprint": "220.1.11",
    }

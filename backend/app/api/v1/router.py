from fastapi import APIRouter, Depends

from app.api.v1.health import router as health_router
from app.api.v1.tasks import router as task_router
from app.api.v1.agents import router as agent_router
from app.api.v1.execution import router as execution_router
from app.api.v1.documents import router as document_router
from app.core.security import require_api_key


router = APIRouter(prefix="/api/v1")

# The health check is open; everything else requires the API key.
router.include_router(health_router)

protected = [Depends(require_api_key)]

router.include_router(task_router, dependencies=protected)
router.include_router(agent_router, dependencies=protected)
router.include_router(execution_router, dependencies=protected)
router.include_router(document_router, dependencies=protected)

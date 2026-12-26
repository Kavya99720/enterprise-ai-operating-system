from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.logging_config import configure_logging
from app.core.security import validate_auth_configuration
from app.api.health import router as health_router
from app.api.v1.router import router as v1_router
from app.core.exception_handler import application_exception_handler
from app.core.exceptions import ApplicationException


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_logging()
    validate_auth_configuration()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Task, agent and document-RAG demo application",
    lifespan=lifespan,
)


# CORS origins come from settings (CORS_ORIGINS).
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.add_exception_handler(
    ApplicationException,
    application_exception_handler
)


app.include_router(health_router)
app.include_router(v1_router)


@app.get("/")
def home():
    return {
        "message": "Enterprise AI Operating System is running",
        "environment": settings.ENVIRONMENT
    }

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.api.health import router as health_router
from app.api.v1.router import router as v1_router
from app.core.exception_handler import application_exception_handler
from app.core.exceptions import ApplicationException


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="AI platform with RAG and autonomous agents"
)


# CORS configuration for React/Vite frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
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
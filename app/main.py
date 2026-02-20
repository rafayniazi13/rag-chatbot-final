from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.api.routes import router as api_router
from app.api.admin import router as admin_router
from app.db.database import init_db
from app.core.logging import setup_logging, get_logger
from app.core.config import settings

setup_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("application_starting", provider=settings.LLM_PROVIDER, model=settings.LLM_MODEL)
    init_db()
    yield
    logger.info("application_shutdown")


app = FastAPI(
    title="RAG Q&A System",
    description="Multi-tenant RAG system with authentication",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix="/api", tags=["API"])
app.include_router(admin_router, prefix="/admin", tags=["Admin"])


@app.get("/health")
def health():
    return {
        "status": "ok",
        "provider": settings.LLM_PROVIDER,
        "model": settings.LLM_MODEL,
    }


@app.get("/")
def root():
    return {
        "message": "RAG Q&A System",
        "docs": "/docs",
        "health": "/health",
    }

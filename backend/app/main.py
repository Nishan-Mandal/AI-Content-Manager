from contextlib import asynccontextmanager
from datetime import datetime, timezone
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.core.logger import logger
from app.core.firebase import firebase_client
from app.api.v1.router import api_v1_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifecycle manager: Initializes Firebase connection, logs active models,
    and handles graceful shutdown.
    """
    logger.info("=" * 60)
    logger.info(f"Starting {settings.APP_NAME} v{settings.APP_VERSION}")
    logger.info(f"Environment: {settings.APP_ENV} (Debug: {settings.DEBUG})")
    logger.info(f"Writer Model: {settings.GEMINI_WRITER_MODEL}")
    logger.info(f"Critic Model: {settings.GEMINI_REVIEW_MODEL}")
    logger.info(f"Firebase Project: {settings.FIREBASE_PROJECT_ID}")
    logger.info(f"Storage Bucket: {settings.FIREBASE_STORAGE_BUCKET}")
    logger.info("=" * 60)

    # Initialize Firebase singleton
    firebase_client.initialize()

    yield

    logger.info(f"Shutting down {settings.APP_NAME}...")

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION or "1.0.0",
    description=(
        "Autonomous, Headless, Domain-Adaptive, Deep-Research Blog Generation Platform "
        "powered by FastAPI, LangGraph, Google Gemini, and Firebase."
    ),
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS Middleware for client integrations
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register master v1 API router
app.include_router(api_v1_router)

@app.get("/", tags=["Health"])
async def root():
    return {
        "status": "online",
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION or "1.0.0",
        "environment": settings.APP_ENV,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "documentation": "/docs"
    }

@app.get("/health", tags=["Health"])
async def health_check():
    return {
        "status": "healthy",
        "firebase_connected": firebase_client.is_initialized,
        "writer_model": settings.GEMINI_WRITER_MODEL,
        "critic_model": settings.GEMINI_REVIEW_MODEL,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"[GlobalException] Unhandled error on {request.method} {request.url.path}: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "Internal Server Error",
            "detail": str(exc) if settings.DEBUG else "An unexpected error occurred while processing your request.",
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
    )

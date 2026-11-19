from fastapi import APIRouter
from app.api.v1.businesses import router as businesses_router
from app.api.v1.articles import router as articles_router
from app.api.v1.refinements import router as refinements_router
from app.api.v1.logs import router as logs_router
from app.api.v1.media import router as media_router

api_v1_router = APIRouter(prefix="/api/v1")

api_v1_router.include_router(businesses_router)
api_v1_router.include_router(articles_router)
api_v1_router.include_router(refinements_router)
api_v1_router.include_router(logs_router)
api_v1_router.include_router(media_router)

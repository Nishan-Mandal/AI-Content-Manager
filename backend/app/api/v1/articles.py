from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query, BackgroundTasks
from app.schemas.article import ArticleGenerateRequest, JobAcceptedResponse, ArticleResponse
from app.schemas.log import GenerationStatusResponse
from app.services.article_service import ArticleService
from app.api.dependencies import get_article_service

router = APIRouter(prefix="/articles", tags=["Articles & Generation"])

@router.post("/generate", response_model=JobAcceptedResponse, status_code=status.HTTP_202_ACCEPTED)
async def generate_article(
    req: ArticleGenerateRequest,
    background_tasks: BackgroundTasks,
    service: ArticleService = Depends(get_article_service)
):
    """
    Asynchronously triggers deep-research domain-adaptive blog generation.
    Returns HTTP 202 Accepted in < 50ms with a generation tracking URL.
    """
    return await service.request_generation(req, background_tasks)

@router.get("/{generation_id}/status", response_model=GenerationStatusResponse)
async def get_generation_status(
    generation_id: str,
    service: ArticleService = Depends(get_article_service)
):
    """
    Polls real-time step-by-step progress and chronological lifecycle logs in Firestore.
    """
    status_doc = await service.get_generation_status(generation_id)
    if not status_doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Generation job '{generation_id}' not found."
        )
    return status_doc

@router.get("/{article_id}", response_model=ArticleResponse)
async def get_article(
    article_id: str,
    service: ArticleService = Depends(get_article_service)
):
    """
    Retrieves the complete generated article including Markdown, HTML, images, and SEO metadata.
    """
    article = await service.get_article(article_id)
    if not article:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Article '{article_id}' not found."
        )
    return article

@router.get("", response_model=List[ArticleResponse])
async def list_articles(
    business_id: Optional[str] = Query(None, description="Filter articles by Business ID"),
    limit: int = Query(default=50, ge=1, le=100),
    service: ArticleService = Depends(get_article_service)
):
    """
    Lists articles across all businesses or filtered by a specific business.
    """
    return await service.list_articles(business_id=business_id, limit=limit)

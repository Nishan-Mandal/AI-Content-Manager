from typing import List
from fastapi import APIRouter, Depends
from app.schemas.article import ArticlePatchRequest, ArticleResponse
from app.schemas.refinement import SurgicalRefineRequest, RollbackRequest, VersionSnapshotResponse
from app.services.refinement_service import RefinementService
from app.api.dependencies import get_refinement_service

router = APIRouter(prefix="/articles", tags=["Surgical Refinement & Version Control"])

@router.post("/{article_id}/refine", response_model=ArticleResponse)
async def refine_article_section(
    article_id: str,
    req: SurgicalRefineRequest,
    service: RefinementService = Depends(get_refinement_service)
):
    """
    Executes a surgical AI rewrite on a specific section, selection, or CTA without altering
    the rest of the document, and automatically commits an immutable version snapshot.
    """
    return await service.surgical_refine(article_id, req)

@router.patch("/{article_id}", response_model=ArticleResponse)
async def patch_article_manually(
    article_id: str,
    req: ArticlePatchRequest,
    service: RefinementService = Depends(get_refinement_service)
):
    """
    Manually edits specific article fields (title, Markdown, SEO tags) and creates a version snapshot.
    """
    return await service.patch_article(article_id, req)

@router.post("/{article_id}/rollback", response_model=ArticleResponse)
async def rollback_article_version(
    article_id: str,
    req: RollbackRequest,
    service: RefinementService = Depends(get_refinement_service)
):
    """
    Performs a 1-click rollback of the article to any previous version snapshot.
    """
    return await service.rollback_version(article_id, req.version_number)

@router.get("/{article_id}/versions", response_model=List[VersionSnapshotResponse])
async def get_article_version_history(
    article_id: str,
    service: RefinementService = Depends(get_refinement_service)
):
    """
    Fetches the complete chronological version history with change summaries and timestamps.
    """
    return await service.get_version_history(article_id)

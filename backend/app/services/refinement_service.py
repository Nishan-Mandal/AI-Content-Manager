from typing import List, Optional, Dict, Any
from datetime import datetime, timezone
from fastapi import HTTPException, status
from app.schemas.refinement import SurgicalRefineRequest, VersionSnapshotResponse
from app.schemas.article import ArticlePatchRequest, ArticleResponse
from app.repositories.article_repository import article_repository, ArticleRepository
from app.repositories.business_repository import business_repository, BusinessRepository
from app.agents.surgical_editor import surgical_editor, SurgicalTextEditor
from app.core.markdown_sync import markdown_sync
from app.core.logger import logger

class RefinementService:
    def __init__(
        self,
        article_repo: Optional[ArticleRepository] = None,
        biz_repo: Optional[BusinessRepository] = None,
        editor: Optional[SurgicalTextEditor] = None
    ):
        self.article_repo = article_repo or article_repository
        self.biz_repo = biz_repo or business_repository
        self.editor = editor or surgical_editor

    async def surgical_refine(self, article_id: str, req: SurgicalRefineRequest) -> ArticleResponse:
        """
        Executes a targeted AI rewrite on a specific section/selection/CTA without disturbing
        the rest of the document, then saves an immutable version snapshot.
        """
        article = await self.article_repo.get_by_id(article_id)
        if not article:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Article with ID '{article_id}' not found."
            )

        business = await self.biz_repo.get_by_id(article.get("business_id", "")) or {}
        biz_key = business.get("gemini_api_key")
        if not biz_key or not str(biz_key).strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    f"Business '{business.get('business_name', article.get('business_id'))}' does not have a Gemini API key configured. "
                    "A business Gemini API key is required for surgical refinement."
                )
            )

        current_markdown = article.get("content_markdown", "")

        updated_markdown, change_summary = await self.editor.execute_surgical_refinement(
            full_markdown=current_markdown,
            scope=req.scope,
            instruction=req.instruction,
            business_profile=business,
            target_heading=req.target_section_heading,
            target_text=req.target_text
        )

        updated_html = markdown_sync.render_html(updated_markdown)
        reading_time = markdown_sync.calculate_reading_time(updated_markdown)
        new_version = article.get("current_version", 1) + 1
        now = datetime.now(timezone.utc).isoformat()

        update_payload = {
            "content_markdown": updated_markdown,
            "content_html": updated_html,
            "reading_time_minutes": reading_time,
            "current_version": new_version,
            "updated_at": now
        }

        # Update document in Firestore
        updated_doc = await self.article_repo.update_doc(article_id, update_payload)
        final_doc = updated_doc or {**article, **update_payload}

        # Save immutable version snapshot
        await self.article_repo.save_version_snapshot(
            article_id=article_id,
            version_number=new_version,
            article_data=final_doc,
            change_summary=change_summary,
            modified_by="ai_refinement"
        )

        logger.info(f"[RefinementService] Surgical refinement applied to {article_id} -> Version {new_version}")
        return ArticleResponse(**final_doc)

    async def patch_article(self, article_id: str, req: ArticlePatchRequest) -> ArticleResponse:
        """
        Manually updates specified fields (title, markdown, excerpt, SEO) and creates a version snapshot.
        """
        article = await self.article_repo.get_by_id(article_id)
        if not article:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Article with ID '{article_id}' not found."
            )

        update_payload: Dict[str, Any] = {
            k: v for k, v in req.model_dump(exclude_unset=True).items() if v is not None
        }

        if not update_payload:
            return ArticleResponse(**article)

        # Re-render HTML if markdown changed
        if "content_markdown" in update_payload:
            update_payload["content_html"] = markdown_sync.render_html(update_payload["content_markdown"])
            update_payload["reading_time_minutes"] = markdown_sync.calculate_reading_time(update_payload["content_markdown"])

        # Re-sync title slug if title changed
        if "title" in update_payload:
            update_payload["slug"] = markdown_sync.generate_slug(update_payload["title"])

        new_version = article.get("current_version", 1) + 1
        update_payload["current_version"] = new_version
        update_payload["updated_at"] = datetime.now(timezone.utc).isoformat()

        updated_doc = await self.article_repo.update_doc(article_id, update_payload)
        final_doc = updated_doc or {**article, **update_payload}

        await self.article_repo.save_version_snapshot(
            article_id=article_id,
            version_number=new_version,
            article_data=final_doc,
            change_summary=f"Manual patch applied ({', '.join(update_payload.keys())})",
            modified_by="manual_patch"
        )

        logger.info(f"[RefinementService] Manual patch applied to {article_id} -> Version {new_version}")
        return ArticleResponse(**final_doc)

    async def rollback_version(self, article_id: str, target_version: int) -> ArticleResponse:
        """
        Rolls back the article to a specific historical version snapshot.
        """
        article = await self.article_repo.get_by_id(article_id)
        if not article:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Article with ID '{article_id}' not found."
            )

        restored_doc = await self.article_repo.rollback_to_version(article_id, target_version)
        if not restored_doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Target version '{target_version}' for article '{article_id}' not found in snapshot history."
            )

        logger.info(f"[RefinementService] Rolled back article {article_id} to v_{target_version}")
        return ArticleResponse(**restored_doc)

    async def get_version_history(self, article_id: str) -> List[VersionSnapshotResponse]:
        """
        Fetches the complete chronological version history snapshots for an article.
        """
        article = await self.article_repo.get_by_id(article_id)
        if not article:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Article with ID '{article_id}' not found."
            )

        versions = await self.article_repo.get_version_history(article_id)
        return [VersionSnapshotResponse(**v) for v in versions]

refinement_service = RefinementService()

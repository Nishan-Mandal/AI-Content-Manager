import uuid
import time
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
from fastapi import BackgroundTasks, HTTPException, status
from app.schemas.article import ArticleGenerateRequest, JobAcceptedResponse, ArticleResponse
from app.schemas.log import GenerationStatusResponse
from app.repositories.business_repository import business_repository
from app.repositories.article_repository import article_repository
from app.repositories.log_repository import log_repository
from app.agents.graph import blog_graph
from app.core.logger import logger

class ArticleService:
    def __init__(self):
        self.article_repo = article_repository
        self.business_repo = business_repository
        self.log_repo = log_repository

    async def request_generation(
        self,
        req: ArticleGenerateRequest,
        background_tasks: BackgroundTasks
    ) -> JobAcceptedResponse:
        """
        Accepts an article generation request and delegates long-running multi-agent
        execution asynchronously in < 50ms (HTTP 202 Accepted).
        """
        # Validate business existence
        biz = await self.business_repo.get_by_id(req.business_id)
        if not biz:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Business profile with ID '{req.business_id}' not found."
            )

        # Validate business Gemini API key presence in business document
        biz_key = biz.get("gemini_api_key")
        if not biz_key or not str(biz_key).strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    f"Business '{biz.get('business_name', req.business_id)}' does not have a Gemini API key. "
                    "Article generation strictly depends on the business Gemini API key. "
                    "Please configure 'gemini_api_key' in the business profile before requesting generation."
                )
            )

        article_id = f"art_{uuid.uuid4().hex[:12]}"
        generation_id = f"gen_{uuid.uuid4().hex[:12]}"

        # Initialize generation log in Firestore
        await self.log_repo.init_generation_log(
            generation_id=generation_id,
            article_id=article_id,
            business_id=req.business_id
        )

        # Queue long-running pipeline in background tasks
        background_tasks.add_task(
            self._execute_pipeline,
            business_id=req.business_id,
            article_id=article_id,
            generation_id=generation_id,
            req_data=req.model_dump()
        )

        logger.info(
            f"[ArticleService] Accepted article generation request: {article_id} "
            f"for business {req.business_id} (Gen ID: {generation_id})"
        )

        return JobAcceptedResponse(
            status="processing",
            article_id=article_id,
            business_id=req.business_id,
            generation_id=generation_id,
            status_url=f"/api/v1/articles/{generation_id}/status",
            estimated_duration_seconds=35,
            created_at=datetime.now(timezone.utc)
        )

    async def _execute_pipeline(
        self,
        business_id: str,
        article_id: str,
        generation_id: str,
        req_data: Dict[str, Any]
    ):
        """
        Asynchronous background task runner that executes the compiled LangGraph pipeline.
        """
        logger.info(f"[BackgroundRunner] Starting LangGraph pipeline for article {article_id}")
        start_time = time.time()
        initial_state = {
            "business_id": business_id,
            "article_id": article_id,
            "generation_id": generation_id,
            "user_target_keyword": req_data.get("target_keyword"),
            "word_count_target": req_data.get("word_count_target", 2000),
            "webhook_url": req_data.get("webhook_url"),
            "social_platforms": req_data.get("social_platforms"),
            "review_iteration": 0
        }

        try:
            result = await blog_graph.ainvoke(initial_state)
            total_duration = round(time.time() - start_time, 2)
            if result and result.get("error"):
                err_msg = str(result.get("error"))
                logger.error("[BackgroundRunner] Pipeline terminated with error: {}", err_msg)
                await self.log_repo.fail_generation_log(
                    generation_id,
                    err_msg,
                    total_duration_sec=total_duration
                )
                await self.article_repo.update_doc(article_id, {"status": "failed"})
            else:
                logger.info(f"[BackgroundRunner] LangGraph pipeline finished successfully for article {article_id}")
                await self.log_repo.complete_generation_log(
                    generation_id,
                    total_duration_sec=total_duration
                )
        except Exception as e:
            total_duration = round(time.time() - start_time, 2)
            err_msg = f"{type(e).__name__}: {str(e)}" if str(e) else type(e).__name__
            logger.error(f"[BackgroundRunner] Fatal exception during pipeline execution: {err_msg}", exc_info=True)
            await self.log_repo.fail_generation_log(
                generation_id,
                err_msg,
                total_duration_sec=total_duration
            )
            await self.article_repo.update_doc(article_id, {"status": "failed"})

    async def get_generation_status(self, generation_id: str) -> Optional[GenerationStatusResponse]:
        """
        Retrieves real-time progress and chronological status tracking logs.
        """
        log_doc = await self.log_repo.get_by_id(generation_id)
        if not log_doc:
            return None

        # Compute elapsed time if started
        elapsed_sec = None
        created_str = log_doc.get("created_at")
        if created_str:
            try:
                created_dt = datetime.fromisoformat(created_str)
                now_dt = datetime.now(timezone.utc) if created_dt.tzinfo else datetime.utcnow()
                elapsed_sec = round((now_dt - created_dt).total_seconds(), 2)
            except Exception:
                pass

        return GenerationStatusResponse(
            generation_id=log_doc.get("generation_id", generation_id),
            article_id=log_doc.get("article_id", ""),
            business_id=log_doc.get("business_id", ""),
            overall_status=log_doc.get("overall_status", "processing"),
            current_step=log_doc.get("current_step", "context_loading"),
            progress_percentage=log_doc.get("progress_percentage", 0),
            elapsed_seconds=elapsed_sec,
            steps=log_doc.get("steps", [])
        )

    async def get_article(self, article_id: str) -> Optional[ArticleResponse]:
        doc = await self.article_repo.get_by_id(article_id)
        if not doc:
            return None
        return ArticleResponse(**doc)

    async def list_articles(self, business_id: Optional[str] = None, limit: int = 50) -> List[ArticleResponse]:
        if business_id:
            docs = await self.article_repo.query_by_field("business_id", business_id, limit=limit)
        else:
            docs = await self.article_repo.list_all(limit=limit)
        return [ArticleResponse(**d) for d in docs]

article_service = ArticleService()

import httpx
from typing import Dict, Any
from app.agents.base_node import BaseAgentNode
from app.agents.state import BlogState
from app.core.logger import logger

class WebhookNotifierNode(BaseAgentNode):
    """
    Final pipeline node that dispatches the article completion event
    to the client's webhook_url if specified in BlogState.
    """

    @property
    def step_name(self) -> str:
        return "webhook_notification"

    @property
    def display_name(self) -> str:
        return "Webhook Notification"

    @property
    def progress_percentage(self) -> int:
        return 100

    async def execute(self, state: BlogState) -> Dict[str, Any]:
        webhook_url = state.get("webhook_url")
        if not webhook_url:
            return {
                f"{self.step_name}_summary": "Skipped (no webhook_url specified)"
            }

        article_id = state.get("article_id")
        generation_id = state.get("generation_id")
        business_id = state.get("business_id")
        topic = state.get("chosen_topic", "Article")
        hero_image_url = state.get("hero_image_url")

        payload = {
            "event": "article.completed",
            "article_id": article_id,
            "generation_id": generation_id,
            "business_id": business_id,
            "title": topic,
            "slug": state.get("slug"),
            "article_url": state.get("article_url"),
            "hero_image_url": hero_image_url,
            "social_media_posts": state.get("social_media_posts", {}),
            "social_posting_results": state.get("social_posting_results", {}),
            "status": "completed"
        }

        # 35.0s timeout to comfortably accommodate Cloud Functions / serverless cold starts
        try:
            async with httpx.AsyncClient(timeout=35.0) as client:
                response = await client.post(str(webhook_url), json=payload)
                if response.status_code >= 400:
                    raise RuntimeError(
                        f"Webhook endpoint returned HTTP {response.status_code}: {response.text[:200]}"
                    )
                
                summary = f"Delivered webhook to {webhook_url} (HTTP {response.status_code})"
                logger.info(f"[WebhookNotifier] {summary}")
                return {
                    f"{self.step_name}_summary": summary
                }
        except Exception as e:
            err_msg = f"{type(e).__name__}: {str(e)}" if str(e) else f"{type(e).__name__} (Connection timeout / unreachable)"
            logger.error(f"[WebhookNotifier] Webhook delivery failed: {err_msg}")
            raise RuntimeError(f"Webhook delivery failed for {webhook_url} ({err_msg})") from e

import httpx
from typing import Dict, Any
from app.agents.base_node import BaseAgentNode
from app.agents.state import BlogState
from app.core.logger import logger

class WebhookNotifierNode(BaseAgentNode):
    """
    Final pipeline node that sends a fire-and-forget completion event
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
            "hero_image_url": hero_image_url,
            "status": "completed"
        }

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.post(str(webhook_url), json=payload)
                summary = f"Notified {webhook_url} (HTTP {response.status_code})"
                logger.info(f"[WebhookNotifier] {summary}")
        except Exception as e:
            # Catch errors so webhook delivery issues never fail the article generation
            summary = f"Webhook failed: {str(e)}"
            logger.warning(f"[WebhookNotifier] Failed to notify {webhook_url}: {e}")

        return {
            f"{self.step_name}_summary": summary
        }

from typing import Dict, Any
from app.agents.base_node import BaseAgentNode
from app.agents.state import BlogState
from app.repositories.article_repository import article_repository
from app.core.markdown_sync import markdown_sync
from app.core.logger import logger

class PersisterNode(BaseAgentNode):
    @property
    def step_name(self) -> str:
        return "firestore_persisting"

    @property
    def display_name(self) -> str:
        return "Article Persistence"

    @property
    def progress_percentage(self) -> int:
        return 100

    async def execute(self, state: BlogState) -> Dict[str, Any]:
        article_id = state["article_id"]
        business_id = state["business_id"]
        topic = state.get("chosen_topic", "Article")
        final_markdown = state.get("final_markdown", state.get("draft_markdown", ""))
        final_html = state.get("final_html", "")
        citations = state.get("research_citations", [])
        seo_data = state.get("seo_metadata", {})
        audit = state.get("review_audit")

        reading_time = markdown_sync.calculate_reading_time(final_markdown)
        slug = markdown_sync.generate_slug(topic)
        excerpt = final_markdown.split('\n\n')[0][:200] if final_markdown else ""

        hero_image_url = state.get("hero_image_url")
        article_images = state.get("article_images", [])

        article_payload = {
            "article_id": article_id,
            "business_id": business_id,
            "status": "completed",
            "title": topic,
            "slug": slug,
            "hero_image_url": hero_image_url,
            "article_images": article_images,
            "reading_time_minutes": reading_time,
            "excerpt": excerpt,
            "content_markdown": final_markdown,
            "content_html": final_html,
            "citations": citations,
            "seo": seo_data,
            "review_audit": audit.model_dump() if audit else None
        }

        # 1. Save complete article in Firestore
        await article_repository.create_article(article_id, article_payload)

        summary = f"Saved complete article to Firestore for business '{business_id}'"

        return {
            "execution_completed": True,
            f"{self.step_name}_summary": summary
        }

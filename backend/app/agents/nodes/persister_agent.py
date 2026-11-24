from typing import Dict, Any, List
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
        return 95

    async def execute(self, state: BlogState) -> Dict[str, Any]:
        article_id = state["article_id"]
        business_id = state["business_id"]
        topic = state.get("chosen_topic", "Article")
        final_markdown = state.get("draft_markdown", "")
        
        # 1. Format URL slug, reading time, and clean description
        reading_time = markdown_sync.calculate_reading_time(final_markdown)
        slug = markdown_sync.generate_slug(topic)
        description = final_markdown.split('\n\n')[0][:250] if final_markdown else f"Comprehensive guide to {topic}."

        hero_image_url = state.get("hero_image_url")
        article_images = state.get("article_images", [])
        business_profile = state.get("business_profile", {})
        domain = business_profile.get("domain", "needmet.in").strip().rstrip("/")
        clean_domain = domain if domain.startswith("http") else f"https://{domain}"
        article_url = f"{clean_domain}/blog/{article_id}/{slug}"

        # 2. Clean article document (stores only final Markdown, hero image, and canonical backlink URL)
        article_payload = {
            "article_id": article_id,
            "business_id": business_id,
            "status": "completed",
            "title": topic,
            "slug": slug,
            "article_url": article_url,
            "description": description,
            "hero_image_url": hero_image_url,
            "article_images": article_images,
            "reading_time_minutes": reading_time,
            "content_markdown": final_markdown
        }

        # 3. Save clean article in Firestore
        await article_repository.create_article(article_id, article_payload)

        summary = f"Saved clean article '{slug}' to Firestore for business '{business_id}'"

        return {
            "slug": slug,
            "article_url": article_url,
            "final_markdown": final_markdown,
            "execution_completed": True,
            f"{self.step_name}_summary": summary
        }

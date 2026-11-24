import asyncio
from typing import Dict, Any, List
from app.agents.base_node import BaseAgentNode
from app.agents.state import BlogState
from app.config import settings
from app.services.image_generation_service import ImageGenerationService
from app.core.logger import logger

class ImageAgentNode(BaseAgentNode):
    @property
    def step_name(self) -> str:
        return "visual_generation"

    @property
    def display_name(self) -> str:
        return "AI Visual Asset Generation & Storage"

    @property
    def progress_percentage(self) -> int:
        return 55

    async def execute(self, state: BlogState) -> Dict[str, Any]:
        if not getattr(settings, "ENABLE_IMAGE_GENERATION", True):
            logger.info("[ImageAgent] AI Image generation explicitly disabled in configuration. Skipping.")
            return {
                "hero_image_url": None,
                "article_images": [],
                f"{self.step_name}_summary": "AI image generation disabled; proceeding without images."
            }

        topic = state.get("chosen_topic", "Article")
        article_id = state.get("article_id", "default_article")
        outline = state.get("outline", {})
        h1_title = outline.get("h1_title", topic)
        sections = outline.get("sections", [])
        api_key = state.get("gemini_api_key")
        domain = state.get("industry_domain", "general")

        logger.info(f"[ImageAgent] Generating copyright-free AI visual assets for topic: '{h1_title}'...")

        # 1. Generate Primary Hero Visual (16:9 widescreen aspect ratio)
        # Uses clean query/prompt from outline or fallback to H1 title
        hero_prompt = outline.get("hero_image_query") or h1_title
        hero_asset = await ImageGenerationService.generate_and_store_image(
            prompt=hero_prompt,
            article_id=article_id,
            image_type="hero",
            aspect_ratio="16:9",
            api_key=api_key,
            domain=domain
        )
        hero_image_url = hero_asset.get("url")

        article_images: List[Dict[str, Any]] = [hero_asset]

        # 2. Generate 1 Content Visual for the article body
        target_section = next((s for s in sections if s.get("image_query")), None)
        if not target_section and sections:
            target_section = sections[1] if len(sections) > 1 else sections[0]

        if target_section:
            content_prompt = target_section.get("image_query") or target_section.get("heading", "")
            try:
                content_asset = await ImageGenerationService.generate_and_store_image(
                    prompt=content_prompt,
                    article_id=article_id,
                    image_type="content",
                    aspect_ratio="16:9",
                    api_key=api_key,
                    domain=domain
                )
                content_asset["section_heading"] = target_section.get("heading", "")
                article_images.append(content_asset)
            except Exception as e:
                logger.warning(
                    f"[ImageAgent] Non-critical: Failed to generate content visual for '{target_section.get('heading')}': {e}"
                )

        summary = (
            f"Successfully generated & stored 1 Hero visual and {len(article_images)-1} content visual "
            f"in Firebase Storage ({hero_asset.get('source', 'AI Generated')})"
        )
        logger.info(f"[ImageAgent] {summary}")

        return {
            "hero_image_url": hero_image_url,
            "article_images": article_images,
            f"{self.step_name}_summary": summary
        }

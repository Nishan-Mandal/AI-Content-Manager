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
        word_target = state.get("word_count_target", 2000)
        api_key = state.get("gemini_api_key")
        domain = state.get("industry_domain", "general")

        # Scale body/content visuals by target length: 1 for <2500 words (2 total), 2 for 2500-4000+ words (3 total)
        desired_content_count = 2 if word_target >= 2500 else 1

        logger.info(
            f"[ImageAgent] Generating copyright-free AI visual assets for topic: '{h1_title}' "
            f"(1 hero + up to {desired_content_count} content visual(s))..."
        )

        # 1. Prepare Hero & Content image tasks to run in parallel
        hero_prompt = outline.get("hero_image_query") or h1_title
        tasks = [
            ImageGenerationService.generate_and_store_image(
                prompt=hero_prompt,
                article_id=article_id,
                image_type="hero",
                aspect_ratio="16:9",
                api_key=api_key,
                domain=domain
            )
        ]

        # Select distinct sections: prioritize sections with explicit image_query, then evenly spaced fallbacks
        selected_sections: List[Dict[str, Any]] = []
        selected_indices = set()
        for idx, s in enumerate(sections):
            if s.get("image_query") and len(selected_sections) < desired_content_count:
                selected_sections.append(s)
                selected_indices.add(idx)

        if len(selected_sections) < desired_content_count and sections:
            fallback_order = [1, len(sections) - 2, 0, len(sections) - 1] + list(range(len(sections)))
            for idx in fallback_order:
                if 0 <= idx < len(sections) and idx not in selected_indices:
                    selected_sections.append(sections[idx])
                    selected_indices.add(idx)
                    if len(selected_sections) >= desired_content_count:
                        break

        for sec in selected_sections:
            content_prompt = sec.get("image_query") or sec.get("heading", "")
            tasks.append(
                ImageGenerationService.generate_and_store_image(
                    prompt=content_prompt,
                    article_id=article_id,
                    image_type="content",
                    aspect_ratio="16:9",
                    api_key=api_key,
                    domain=domain
                )
            )

        results = await asyncio.gather(*tasks, return_exceptions=True)
        hero_result = results[0]
        if isinstance(hero_result, Exception):
            raise hero_result

        hero_asset = hero_result
        hero_image_url = hero_asset.get("url")
        article_images: List[Dict[str, Any]] = [hero_asset]

        for sec, content_result in zip(selected_sections, results[1:]):
            if isinstance(content_result, Exception):
                logger.warning(
                    f"[ImageAgent] Non-critical: Failed to generate content visual for '{sec.get('heading')}': {content_result}"
                )
            else:
                content_result["section_heading"] = sec.get("heading", "")
                article_images.append(content_result)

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

from typing import Dict, Any, List
from langchain_core.messages import HumanMessage
from app.agents.base_node import BaseAgentNode
from app.agents.state import BlogState
from app.core.llm_factory import LLMFactory
from app.schemas.social import SocialMediaPayload
from app.agents.prompts.social_prompts import SOCIAL_MEDIA_PROMPT
from app.repositories.article_repository import article_repository
from app.core.logger import logger

class SocialContentGeneratorNode(BaseAgentNode):
    """
    Agent node that analyzes the finalized article, hero image, and canonical backlink URL
    to generate tailored social media copy, keywords, and hashtags for business-selected platforms.
    """

    @property
    def step_name(self) -> str:
        return "social_content_generation"

    @property
    def display_name(self) -> str:
        return "Social Media Content Generation"

    @property
    def progress_percentage(self) -> int:
        return 96

    async def execute(self, state: BlogState) -> Dict[str, Any]:
        business = state.get("business_profile", {})
        article_id = state.get("article_id")
        topic = state.get("chosen_topic", "Article")
        hero_image_url = state.get("hero_image_url")
        article_url = state.get("article_url", "")
        api_key = state.get("gemini_api_key")

        # 1. Determine active platforms (request override > business profile > empty)
        configured_platforms = (
            state.get("social_platforms") 
            or business.get("social_platforms") 
            or []
        )
        active_platforms = [
            p.lower().strip() 
            for p in configured_platforms 
            if p.lower().strip() in ["facebook", "instagram", "linkedin"]
        ]

        # 2. Fast bypass if no platforms selected
        if not active_platforms:
            summary = "Skipped social media generation (no platforms configured by business)."
            logger.info(f"[SocialContentGenerator] {summary}")
            return {
                "social_media_posts": {},
                f"{self.step_name}_summary": summary
            }

        logger.info(f"[SocialContentGenerator] Generating social posts for: {active_platforms}")

        # Extract title and high-level structure from outline (avoiding sending the whole blog)
        outline = state.get("outline") or {}
        title = outline.get("h1_title") or topic

        takeaways = outline.get("key_takeaways")
        if not takeaways:
            sections = outline.get("sections", [])
            takeaways = [s.get("heading") for s in sections if s.get("heading")]

        structure_text = "\n".join(f"- {item}" for item in takeaways[:5]) if takeaways else f"- {title}"

        # 3. Format prompt with single canonical URL and macro structure
        prompt = SOCIAL_MEDIA_PROMPT.format(
            business_name=business.get("business_name", "NeedMet"),
            target_audience=business.get("target_audience", "General audience"),
            brand_tone=business.get("brand_tone", "Authoritative, practical, and data-backed"),
            title=title,
            article_url=article_url,
            structure=structure_text,
            requested_platforms=", ".join(active_platforms)
        )

        # 4. Invoke LLM with structured Pydantic output
        llm = LLMFactory.get_writer_llm(api_key=api_key, temperature=0.7)
        structured_llm = llm.with_structured_output(SocialMediaPayload)
        result: SocialMediaPayload = await structured_llm.ainvoke([HumanMessage(content=prompt)])

        posts_dict = result.model_dump(exclude_none=True)

        # 5. Programmatically attach hero image and canonical article URL to all generated platforms
        for platform_key, post_data in posts_dict.items():
            if isinstance(post_data, dict):
                if hero_image_url and not post_data.get("image_url"):
                    post_data["image_url"] = hero_image_url
                if article_url and not post_data.get("article_link"):
                    post_data["article_link"] = article_url

        # 6. Save generated social post drafts to Firestore article document
        if article_id:
            await article_repository.update_doc(article_id, {
                "social_media_posts": posts_dict
            })
            logger.info(f"[SocialContentGenerator] Saved social media post drafts to article {article_id} in Firestore.")

        summary = f"Generated social copy for {len(posts_dict)} platform(s): {list(posts_dict.keys())}"
        return {
            "social_media_posts": posts_dict,
            f"{self.step_name}_summary": summary
        }


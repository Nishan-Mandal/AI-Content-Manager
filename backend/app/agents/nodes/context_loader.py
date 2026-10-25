from typing import Dict, Any, List
from app.agents.base_node import BaseAgentNode
from app.agents.state import BlogState
from app.repositories.business_repository import business_repository
from app.repositories.article_repository import article_repository
from app.core.logger import logger

class ContextLoaderNode(BaseAgentNode):
    @property
    def step_name(self) -> str:
        return "context_loading"

    @property
    def display_name(self) -> str:
        return "Business Context Loading"

    @property
    def progress_percentage(self) -> int:
        return 10

    async def execute(self, state: BlogState) -> Dict[str, Any]:
        business_id = state["business_id"]
        
        # 1. Fetch business profile
        profile = await business_repository.get_by_id(business_id)
        if not profile:
            error_msg = f"Business profile '{business_id}' not found in Firestore. A registered business profile is required for article generation."
            logger.error(f"[ContextLoader] {error_msg}")
            raise ValueError(error_msg)

        # 2. Fetch recent published articles for this business using Firestore index (latest 15)
        past_articles = await article_repository.get_latest_by_business(business_id, limit=15)
        past_topics: List[str] = [a.get("title") for a in past_articles if a.get("title")]

        # 3. Extract Gemini API key directly from business profile document
        api_key = profile.get("gemini_api_key")
        if not api_key or not str(api_key).strip():
            error_msg = (
                f"Business '{profile.get('business_name', business_id)}' (ID: {business_id}) "
                "does not have a Gemini API key configured. Generation strictly depends on the business Gemini API key."
            )
            logger.error(f"[ContextLoader] {error_msg}")
            raise ValueError(error_msg)

        api_key = str(api_key).strip()
        logger.info(f"[ContextLoader] Loaded Gemini API key from business profile for '{profile.get('business_name')}'")

        summary = f"Loaded profile for '{profile.get('business_name')}' and {len(past_topics)} past article titles"

        return {
            "business_profile": profile,
            "gemini_api_key": api_key,
            "industry_domain": profile.get("industry_domain", "tech"),
            "past_topics": past_topics,
            "review_iteration": 0,
            f"{self.step_name}_summary": summary
        }

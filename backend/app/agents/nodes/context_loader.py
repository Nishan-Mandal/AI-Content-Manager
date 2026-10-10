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

        # 2. Fetch recent article titles to prevent duplicate topics
        past_articles = await article_repository.query_by_field("business_id", business_id, limit=20)
        past_topics: List[str] = [a.get("title") for a in past_articles if a.get("title")]

        summary = f"Loaded profile for '{profile.get('business_name')}' and {len(past_topics)} past article titles"

        return {
            "business_profile": profile,
            "industry_domain": profile.get("industry_domain", "tech"),
            "past_topics": past_topics,
            "review_iteration": 0,
            f"{self.step_name}_summary": summary
        }

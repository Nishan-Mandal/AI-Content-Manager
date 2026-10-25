from typing import Dict, Any, List
from langchain_core.messages import HumanMessage
from app.agents.base_node import BaseAgentNode
from app.agents.state import BlogState
from app.core.llm_factory import LLMFactory
from app.schemas.topic import TopicDiscoveryResult
from app.agents.prompts.topic_prompts import TOPIC_DISCOVERY_PROMPT
from app.core.logger import logger

class TopicDiscoveryNode(BaseAgentNode):
    @property
    def step_name(self) -> str:
        return "topic_discovery"

    @property
    def display_name(self) -> str:
        return "Editorial Topic & Search Query Discovery"

    @property
    def progress_percentage(self) -> int:
        return 20

    async def execute(self, state: BlogState) -> Dict[str, Any]:
        business = state.get("business_profile", {})
        domain_key = state.get("industry_domain", "tech")
        past_topics = state.get("past_topics", [])
        target_kw = state.get("user_target_keyword")
        api_key = state.get("gemini_api_key")

        # Use temperature 0.7 for varied auto-discovery, 0.3 if user provided target keyword
        temp = 0.7 if not target_kw else 0.3
        llm = LLMFactory.get_outline_llm(api_key=api_key, temperature=temp)

        # Format latest 15 published topics for strict prompt deduplication
        past_topics_formatted = "\n".join(f"- {t}" for t in past_topics[:15]) if past_topics else "None yet."
        prompt = TOPIC_DISCOVERY_PROMPT.format(
            industry_domain=domain_key,
            business_name=business.get("business_name", "Business"),
            domain=business.get("domain", "business.io"),
            brand_tone=business.get("brand_tone", "Authoritative, practical, and data-backed"),
            content_pillars=", ".join(business.get("content_pillars", [])) or "Core industry themes",
            target_audience=business.get("target_audience", "Industry Practitioners and Decision Makers"),
            past_topics=past_topics_formatted,
            target_keyword=target_kw if target_kw else "None provided (auto-discover fresh high-intent topic)"
        )

        logger.info(f"[TopicDiscovery] Formulating topic title (Excluded latest {len(past_topics[:15])} past topics)...")
        structured_llm = llm.with_structured_output(TopicDiscoveryResult)
        result: TopicDiscoveryResult = await structured_llm.ainvoke([HumanMessage(content=prompt)])

        chosen_topic = result.chosen_topic.strip().strip('"').strip("'")
        search_queries = result.search_queries

        logger.info(f"[TopicDiscovery] Finalized topic: '{chosen_topic}' with {len(search_queries)} search queries")
        summary = f"Selected topic: '{chosen_topic}' & formulated {len(search_queries)} research queries"

        return {
            "chosen_topic": chosen_topic,
            "search_queries": search_queries,
            f"{self.step_name}_summary": summary
        }

from typing import Dict, Any
from langchain_core.messages import HumanMessage
from app.agents.base_node import BaseAgentNode
from app.agents.state import BlogState
from app.core.llm_factory import LLMFactory
from app.domain_engine.factory import DomainStrategyFactory
from app.schemas.outline import ArticleOutline
from app.agents.prompts.system_prompts import OUTLINE_ARCHITECT_PROMPT
from app.core.logger import logger

class OutlineArchitectNode(BaseAgentNode):
    @property
    def step_name(self) -> str:
        return "outline_architecture"

    @property
    def display_name(self) -> str:
        return "Article Blueprint & Outline Architecture"

    @property
    def progress_percentage(self) -> int:
        return 45

    async def execute(self, state: BlogState) -> Dict[str, Any]:
        business = state.get("business_profile", {})
        domain_key = state.get("industry_domain", "tech")
        strategy = DomainStrategyFactory.get_strategy(domain_key)
        topic = state.get("chosen_topic", "")
        research_notes = state.get("research_summary", "")
        word_target = state.get("word_count_target", 2000)
        api_key = state.get("gemini_api_key")
        llm = LLMFactory.get_outline_llm(api_key=api_key, temperature=0.2)

        prompt = OUTLINE_ARCHITECT_PROMPT.format(
            business_name=business.get("business_name", "Business"),
            domain=business.get("domain", "business.io"),
            industry_domain=domain_key,
            target_audience=business.get("target_audience", "Executives and Practitioners"),
            brand_tone=business.get("brand_tone", strategy.target_voice_instructions),
            brand_cta=business.get("brand_cta", "Learn more on our platform"),
            topic=topic,
            word_count_target=word_target,
            research_summary=research_notes if research_notes else "No external notes. Rely on domain expertise."
        )

        logger.info(f"[OutlineArchitect] Planning complete article blueprint for '{topic}' (Target: {word_target} words)...")

        # Structured generation (retries handled by LLMFactory and LangGraph RetryPolicy)
        structured_llm = llm.with_structured_output(ArticleOutline)
        outline_result: ArticleOutline = await structured_llm.ainvoke([HumanMessage(content=prompt)])
        outline_dict = outline_result.model_dump()

        sections = outline_dict.get("sections", [])
        num_sections = len(sections)
        total_planned_words = sum(s.get("target_word_count", 0) for s in sections) or word_target

        logger.info(
            f"[OutlineArchitect] Blueprint generated successfully: {num_sections} H2 sections | "
            f"Planned words: {total_planned_words} | Topic: '{topic}'"
        )

        summary = f"Architected {num_sections} H2 sections (~{total_planned_words} words) with detailed coverage points & domain elements for '{topic}'"

        return {
            "outline": outline_dict,
            f"{self.step_name}_summary": summary
        }

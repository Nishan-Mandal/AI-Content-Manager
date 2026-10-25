from typing import Dict, Any
from langchain_core.messages import HumanMessage
from app.agents.base_node import BaseAgentNode
from app.agents.state import BlogState
from app.core.llm_factory import LLMFactory
from app.schemas.review import ReviewAuditSchema, SectionCritique
from app.agents.prompts.review_prompts import UNIFIED_REVIEWER_PROMPT
from app.core.logger import logger

class AutoReviewerNode(BaseAgentNode):
    @property
    def step_name(self) -> str:
        return "auto_review"

    @property
    def display_name(self) -> str:
        return "Unified Quality & Fact Critic"

    @property
    def progress_percentage(self) -> int:
        return 75

    async def execute(self, state: BlogState) -> Dict[str, Any]:
        business = state.get("business_profile", {})
        domain_key = state.get("industry_domain", "tech")
        draft = state.get("draft_markdown", "")
        research_notes = state.get("research_summary", "")
        current_iteration = state.get("review_iteration", 0)
        api_key = state.get("gemini_api_key")
        llm = LLMFactory.get_reviewer_llm(api_key=api_key, temperature=0.1)

        prompt = UNIFIED_REVIEWER_PROMPT.format(
            business_name=business.get("business_name", "Business"),
            industry_domain=domain_key,
            target_audience=business.get("target_audience", "Executives"),
            brand_tone=business.get("brand_tone", "Authoritative"),
            research_context=research_notes if research_notes else "No external notes. Fact check using domain expertise.",
            draft_content=draft
        )

        logger.info(f"[AutoReviewer] Evaluating draft quality (Pass #{current_iteration + 1})...")

        structured_llm = llm.with_structured_output(ReviewAuditSchema)
        audit: ReviewAuditSchema = await structured_llm.ainvoke([HumanMessage(content=prompt)])

        # Re-compute weighted overall score deterministically
        calculated_overall = round(
            (audit.factual_grounding_score * 0.30) +
            (audit.domain_depth_score * 0.25) +
            (audit.information_density_score * 0.20) +
            (audit.structural_actionability_score * 0.15) +
            (audit.brand_alignment_score * 0.10),
            2
        )
        audit.overall_score = calculated_overall
        audit.passed_auto_review = calculated_overall >= 8.5

        logger.info(
            f"[AutoReviewer] Audit complete: Score={audit.overall_score}/10 | "
            f"Passed={audit.passed_auto_review} | Flagged Issues={len(audit.targeted_critiques)}"
        )

        summary = (
            f"Audit Score: {audit.overall_score}/10 (Factual: {audit.factual_grounding_score}, "
            f"Depth: {audit.domain_depth_score}, Density: {audit.information_density_score})"
        )

        return {
            "review_audit": audit,
            f"{self.step_name}_summary": summary
        }

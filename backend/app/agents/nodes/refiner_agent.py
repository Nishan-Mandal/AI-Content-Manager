from typing import Dict, Any
from app.agents.base_node import BaseAgentNode
from app.agents.state import BlogState
from app.agents.surgical_editor import surgical_editor
from app.core.logger import logger

class RefinerAgentNode(BaseAgentNode):
    @property
    def step_name(self) -> str:
        return "surgical_refinement"

    @property
    def display_name(self) -> str:
        return "Surgical Refiner & Quality Corrector"

    @property
    def progress_percentage(self) -> int:
        return 78

    async def execute(self, state: BlogState) -> Dict[str, Any]:
        draft = state.get("draft_markdown", "")
        audit = state.get("review_audit")
        business = state.get("business_profile", {})
        current_iterations = state.get("review_iteration", 0)
        iteration = current_iterations + 1

        critiques = audit.targeted_critiques if audit else []
        logger.info(f"[RefinerAgent] Executing refinement pass #{iteration} on {len(critiques)} flagged sections...")

        current_markdown = draft

        for critique in critiques:
            heading = critique.section_heading
            flagged = critique.flagged_text
            instruction = critique.correction_instruction

            logger.debug(f"[RefinerAgent] Fixing section '{heading}': {instruction[:50]}...")
            updated_md, _ = await surgical_editor.execute_surgical_refinement(
                full_markdown=current_markdown,
                scope="section" if heading else "selection",
                instruction=instruction,
                business_profile=business,
                target_heading=heading,
                target_text=flagged
            )
            current_markdown = updated_md

        summary = f"Refined {len(critiques)} flagged sections in pass #{iteration}"

        return {
            "draft_markdown": current_markdown,
            "review_iteration": iteration,
            f"{self.step_name}_summary": summary
        }


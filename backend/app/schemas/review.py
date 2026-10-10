from pydantic import BaseModel, Field
from typing import List

class SectionCritique(BaseModel):
    section_heading: str = Field(description="The exact H2 heading containing the issue")
    issue_type: str = Field(description="Issue category: 'Ungrounded Claim', 'Fluff/Cliché', 'Missing Depth', 'Formatting'")
    flagged_text: str = Field(description="The exact snippet or sentence that requires revision")
    correction_instruction: str = Field(description="Precise instructions on how to fix or rewrite the text")

class ReviewAuditSchema(BaseModel):
    factual_grounding_score: float = Field(ge=0.0, le=10.0, description="Score 0-10: Are claims and statistics backed by research sources?")
    domain_depth_score: float = Field(ge=0.0, le=10.0, description="Score 0-10: Is the technical depth and jargon appropriate for the target ICP?")
    information_density_score: float = Field(ge=0.0, le=10.0, description="Score 0-10: Is the article free of repetitive AI filler and robotic clichés?")
    structural_actionability_score: float = Field(ge=0.0, le=10.0, description="Score 0-10: Are tables, takeaways, checklists, and frameworks present?")
    brand_alignment_score: float = Field(ge=0.0, le=10.0, description="Score 0-10: Is the client CTA and value proposition woven in naturally?")
    overall_score: float = Field(ge=0.0, le=10.0, description="Calculated weighted score out of 10")
    passed_auto_review: bool = Field(description="True if overall_score >= 8.5, False otherwise")
    targeted_critiques: List[SectionCritique] = Field(default_factory=list, description="List of surgical fixes needed if score < 8.5")

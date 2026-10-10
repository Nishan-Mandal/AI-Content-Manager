from pydantic import BaseModel, Field
from typing import Optional, Literal
from datetime import datetime

class SurgicalRefineRequest(BaseModel):
    scope: Literal["selection", "section", "cta", "headline"] = Field(
        default="section",
        description="Scope of modification: 'selection' (sentence/paragraph), 'section' (full H2 block), 'cta' (conclusion), 'headline' (H1/title)"
    )
    target_section_heading: Optional[str] = Field(None, description="The exact H2 heading of the target section (required if scope is 'section')")
    target_text: Optional[str] = Field(None, description="The specific sentence or paragraph to replace (for 'selection' scope)")
    instruction: str = Field(..., description="Natural language prompt explaining what to rewrite, expand, simplify, or adjust")

class RollbackRequest(BaseModel):
    version_number: int = Field(..., ge=1, description="Version number to restore")

class VersionSnapshotResponse(BaseModel):
    version_number: int
    article_id: str
    title: str
    modified_by: str = "ai_refinement" # "ai_refinement" | "manual_patch" | "initial_generation"
    change_summary: Optional[str] = None
    created_at: datetime

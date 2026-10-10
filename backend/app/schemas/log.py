from pydantic import BaseModel, Field
from typing import List, Optional, Literal
from datetime import datetime

class StepRecord(BaseModel):
    step_name: str = Field(..., description="Unique machine identifier for the step")
    display_name: str = Field(..., description="Human-readable title of the step")
    status: Literal["pending", "in_progress", "completed", "failed"] = "pending"
    summary: Optional[str] = Field(None, description="Brief description of what was achieved in this step")
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    duration_sec: Optional[float] = None

class GenerationStepLog(BaseModel):
    generation_id: str
    article_id: str
    business_id: str
    overall_status: Literal["processing", "completed", "failed"] = "processing"
    current_step: str = "context_loading"
    progress_percentage: int = 0
    steps: List[StepRecord] = Field(default_factory=list)
    total_duration_sec: Optional[float] = None
    error_message: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    completed_at: Optional[datetime] = None

class GenerationStatusResponse(BaseModel):
    generation_id: str
    article_id: str
    business_id: str
    overall_status: str
    current_step: str
    progress_percentage: int
    elapsed_seconds: Optional[float] = None
    steps: List[StepRecord] = Field(default_factory=list)

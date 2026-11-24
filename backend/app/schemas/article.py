from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
from datetime import datetime

class ArticleGenerateRequest(BaseModel):
    business_id: str = Field(..., description="Registered Business ID")
    target_keyword: Optional[str] = Field(None, description="Optional target topic/keyword. If omitted, agent discovers fresh angle.")
    word_count_target: int = Field(default=2000, ge=1000, le=4000, description="Target word count")
    webhook_url: Optional[str] = Field(None, description="Optional webhook URL to notify when generation is completed")
    social_platforms: Optional[List[str]] = Field(None, description="Optional override for active social platforms (e.g. ['facebook', 'instagram', 'linkedin'])")

class JobAcceptedResponse(BaseModel):
    status: str = "processing"
    article_id: str
    business_id: str
    generation_id: str
    status_url: str
    estimated_duration_seconds: int = 35
    created_at: datetime

class ArticlePatchRequest(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    content_markdown: Optional[str] = None

class ArticleResponse(BaseModel):
    model_config = {"extra": "ignore"}

    article_id: str
    business_id: str
    status: str = "completed" # "processing" | "completed" | "failed"
    title: str
    slug: str
    description: str
    reading_time_minutes: int
    hero_image_url: Optional[str] = None
    article_images: Optional[List[Dict[str, Any]]] = None
    article_url: Optional[str] = None
    content_markdown: str
    social_media_posts: Optional[Dict[str, Any]] = None
    social_posting_results: Optional[Dict[str, Any]] = None
    current_version: int = 1
    created_at: datetime
    updated_at: datetime

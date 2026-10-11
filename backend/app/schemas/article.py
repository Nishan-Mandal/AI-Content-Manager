from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
from datetime import datetime
from app.schemas.review import ReviewAuditSchema

class ResearchCitation(BaseModel):
    source_name: str
    url: str
    snippet: Optional[str] = None

class SEOMetadata(BaseModel):
    meta_title: str
    meta_description: str
    focus_keywords: List[str] = Field(default_factory=list)
    schema_json_ld: Dict[str, Any] = Field(default_factory=dict)

class ArticleGenerateRequest(BaseModel):
    business_id: str = Field(..., description="Registered Business ID")
    target_keyword: Optional[str] = Field(None, description="Optional target topic/keyword. If omitted, agent discovers fresh angle.")
    word_count_target: int = Field(default=2000, ge=1000, le=4000, description="Target word count")
    webhook_url: Optional[str] = Field(None, description="Optional webhook URL to notify when generation is completed")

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
    content_markdown: Optional[str] = None
    excerpt: Optional[str] = None
    meta_title: Optional[str] = None
    meta_description: Optional[str] = None

class ArticleResponse(BaseModel):
    article_id: str
    business_id: str
    status: str = "completed" # "processing" | "completed" | "failed"
    title: str
    slug: str
    reading_time_minutes: int
    excerpt: str
    hero_image_url: Optional[str] = None
    article_images: List[Dict[str, Any]] = Field(default_factory=list)
    content_markdown: str
    content_html: str
    citations: List[ResearchCitation] = Field(default_factory=list)
    seo: SEOMetadata
    review_audit: Optional[ReviewAuditSchema] = None
    current_version: int = 1
    created_at: datetime
    updated_at: datetime

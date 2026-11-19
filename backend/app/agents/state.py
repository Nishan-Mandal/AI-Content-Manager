from typing import TypedDict, List, Dict, Any, Optional
from app.schemas.review import ReviewAuditSchema

class BlogState(TypedDict, total=False):
    # Identifiers
    generation_id: str
    article_id: str
    business_id: str
    
    # Request Input Configuration
    user_target_keyword: Optional[str]
    word_count_target: int
    webhook_url: Optional[str]
    gemini_api_key: Optional[str]
    
    # Business Context & Domain Strategy
    business_profile: Dict[str, Any]
    past_topics: List[str]
    industry_domain: str
    
    # Generated Artifacts through Pipeline
    chosen_topic: str
    search_queries: List[str]
    research_summary: str
    research_citations: List[Dict[str, Any]]
    outline: Dict[str, Any]
    hero_image_url: Optional[str]
    article_images: List[Dict[str, Any]]
    draft_markdown: str
    
    # Review & Refinement Loop State
    review_audit: Optional[ReviewAuditSchema]
    review_iteration: int
    
    # Final Presentation & Publication
    slug: str
    article_url: str
    final_markdown: str

    # Social Media Automation
    social_platforms: Optional[List[str]]
    social_media_posts: Optional[Dict[str, Any]]
    social_posting_results: Optional[Dict[str, Any]]
    
    # Error & Status
    error: Optional[str]
    execution_completed: bool

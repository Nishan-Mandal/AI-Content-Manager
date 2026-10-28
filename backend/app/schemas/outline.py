from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any

class OutlineSection(BaseModel):
    section_number: int = Field(..., description="Sequential section number (1, 2, 3, ...)")
    heading: str = Field(..., description="Authoritative and engaging H2 heading for this section")
    subsections: List[str] = Field(default_factory=list, description="List of H3 subheadings or sub-topics to cover")
    target_word_count: int = Field(..., description="Target word count budget allocated for this section")
    section_goal: str = Field(..., description="Core purpose, thesis, and strategic takeaway of this section")
    detailed_points_to_cover: List[str] = Field(
        ..., 
        description="Comprehensive, in-depth bullet points specifying exact arguments, practical advice, service details, failure modes, or actionable steps to write in this section"
    )
    data_and_citations: List[str] = Field(
        default_factory=list, 
        description="Specific research findings, data points, statistics, or source references to weave into this section"
    )
    special_elements: List[str] = Field(
        default_factory=list,
        description=(
            "Required structural elements for this section. "
            "For non-technical topics (B2B SaaS, FinTech, Healthcare, D2C, Lifestyle, Consulting, Services): "
            "strictly assign 'Markdown comparison table', 'Step-by-step checklist', 'Decision matrix', 'Callout box', 'Pros/Cons summary'. "
            "NEVER assign code blocks, YAML, or CLI snippets to non-technical topics. "
            "For technical software/engineering topics ONLY: 'YAML/CLI configuration snippet', 'Code sample', 'Architecture diagram'."
        )
    )
    flow_transition: Optional[str] = Field(
        None, 
        description="Brief note on how this section logically transitions to the next section"
    )
    image_query: Optional[str] = Field(
        None,
        description="Concise 2 to 4 word photographic Google Images search query if this section needs a visual illustration (e.g., 'financial audit report', 'cloud server architecture', 'modern storefront'). Never use full sentences."
    )

class CTAPlan(BaseModel):
    call_to_action_heading: str = Field(..., description="H2 heading for the concluding and action-oriented section")
    business_alignment: str = Field(..., description="How this section naturally introduces the business and its value proposition")
    target_cta_text: str = Field(..., description="Specific call-to-action message and next step for the reader")

class ArticleOutline(BaseModel):
    h1_title: str = Field(..., description="Compelling, high-impact H1 title optimized for search intent and editorial authority")
    hero_image_query: str = Field(
        default="", 
        description="Concise 2 to 4 word photographic Google Images search query for the main hero image (e.g. 'enterprise analytics dashboard', 'cloud cluster topology', 'retail storefront interior'). Avoid titles or filler words."
    )
    core_angle_and_hook: str = Field(..., description="The provocative opening hook, contrarian angle, or central narrative premise")
    target_total_words: int = Field(..., description="Total target word count for the entire article")
    estimated_reading_time_minutes: int = Field(..., description="Estimated reading time in minutes")
    key_takeaways: List[str] = Field(default_factory=list, description="3-4 executive summary bullet points highlighting core insights upfront")
    sections: List[OutlineSection] = Field(default_factory=list, description="Comprehensive list of planned H2 sections covering the full depth of the topic")
    cta_plan: CTAPlan = Field(..., description="Strategic concluding business CTA plan")

from typing import Dict, Any
from app.agents.base_node import BaseAgentNode
from app.agents.state import BlogState
from app.core.markdown_sync import markdown_sync
from app.core.logger import logger

class SEOCriticNode(BaseAgentNode):
    @property
    def step_name(self) -> str:
        return "seo_synthesis"

    @property
    def display_name(self) -> str:
        return "SEO & Schema.org JSON-LD Synthesis"

    @property
    def progress_percentage(self) -> int:
        return 92

    async def execute(self, state: BlogState) -> Dict[str, Any]:
        topic = state.get("chosen_topic", "Article")
        markdown_content = state.get("draft_markdown", "")
        business = state.get("business_profile", {})

        # 1. Generate clean HTML
        html_content = markdown_sync.markdown_to_html(markdown_content)

        # 2. Generate Meta fields & Schema.org JSON-LD
        slug = markdown_sync.generate_slug(topic)
        meta_title = f"{topic}"
        meta_desc = f"Discover actionable strategies and deep industry benchmarks for {topic}. A comprehensive guide by {business.get('business_name', 'Research Team')}."
        
        hero_image_url = state.get("hero_image_url")
        schema_json = markdown_sync.build_schema_json_ld(
            title=meta_title,
            description=meta_desc,
            author_name=business.get("business_name", "Research Team"),
            hero_image_url=hero_image_url
        )

        seo_data = {
            "meta_title": meta_title,
            "meta_description": meta_desc,
            "focus_keywords": [topic, business.get("industry_domain", "industry"), "best practices 2026"],
            "schema_json_ld": schema_json
        }

        summary = f"Compiled SEO metadata, slug '{slug}', and Schema.org JSON-LD"

        return {
            "final_markdown": markdown_content,
            "final_html": html_content,
            "seo_metadata": seo_data,
            f"{self.step_name}_summary": summary
        }

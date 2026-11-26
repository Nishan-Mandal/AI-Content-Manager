import json
import re
from typing import Dict, Any, List, Optional
from langchain_core.messages import HumanMessage
from app.agents.base_node import BaseAgentNode
from app.agents.state import BlogState
from app.core.llm_factory import LLMFactory
from app.domain_engine.factory import DomainStrategyFactory
from app.agents.prompts.system_prompts import SYSTEM_BASE_WRITER_PROMPT, LONG_FORM_WRITER_PROMPT
from app.core.logger import logger

class SectionWriterNode(BaseAgentNode):
    @property
    def step_name(self) -> str:
        return "section_drafting"

    @property
    def display_name(self) -> str:
        return "Long-Form Section Drafting"

    @property
    def progress_percentage(self) -> int:
        return 60

    def _sanitize_non_technical_markdown(self, markdown_text: str) -> str:
        """
        Unwraps or strips any stray code blocks (```) from non-technical articles,
        ensuring that pricing, lists, addresses, and tips remain clean prose/tables.
        """
        def unwrap_code(match):
            inner = match.group(1).strip()
            return f"\n\n{inner}\n\n"

        # Match ```lang ... ``` and unwrap inner content
        sanitized = re.sub(r'```(?:[a-zA-Z0-9_-]+)?\s*\n([\s\S]*?)\n```', unwrap_code, markdown_text)
        # Clean any remaining stray backtick fences
        sanitized = re.sub(r'```', '', sanitized)
        return sanitized

    def _inject_missing_images(
        self,
        draft_markdown: str,
        h1_title: str,
        hero_image_url: Optional[str],
        article_images: Optional[List[Dict[str, Any]]]
    ) -> str:
        """Ensures hero and all content images are embedded in the markdown if omitted by the LLM."""
        if hero_image_url and hero_image_url not in draft_markdown:
            hero_tag = f"\n\n![{h1_title}]({hero_image_url})\n\n"
            if "> - " in draft_markdown:
                last_takeaway = draft_markdown.rfind("\n>")
                nl_after = draft_markdown.find("\n", last_takeaway + 1)
                if nl_after != -1:
                    draft_markdown = draft_markdown[:nl_after] + hero_tag + draft_markdown[nl_after:].lstrip("\n")
                else:
                    draft_markdown = draft_markdown + hero_tag
            elif draft_markdown.startswith("# "):
                first_nl = draft_markdown.find("\n")
                if first_nl != -1:
                    draft_markdown = draft_markdown[:first_nl] + hero_tag + draft_markdown[first_nl:].lstrip("\n")
                else:
                    draft_markdown = draft_markdown + hero_tag
            else:
                draft_markdown = f"{hero_tag}\n{draft_markdown}"

        for img in (article_images or []):
            url = img.get("url")
            if not url or img.get("type") not in ("section", "content") or url in draft_markdown:
                continue

            sec_heading = (img.get("section_heading") or "").strip()
            alt_text = img.get("alt") or sec_heading or h1_title
            img_tag = f"\n\n![{alt_text}]({url})\n\n"

            inserted = False
            if sec_heading:
                pattern = re.compile(rf"^(#{{2,3}}\s+.*{re.escape(sec_heading)}.*)$", re.IGNORECASE | re.MULTILINE)
                match = pattern.search(draft_markdown)
                if match:
                    end_pos = match.end()
                    draft_markdown = draft_markdown[:end_pos] + img_tag + draft_markdown[end_pos:].lstrip("\n")
                    inserted = True

            if not inserted:
                h2_matches = list(re.finditer(r"^##\s+.+$", draft_markdown, re.MULTILINE))
                if h2_matches:
                    target_match = h2_matches[len(h2_matches) // 2]
                    end_pos = target_match.end()
                    draft_markdown = draft_markdown[:end_pos] + img_tag + draft_markdown[end_pos:].lstrip("\n")
                else:
                    draft_markdown = draft_markdown.rstrip() + img_tag

        return draft_markdown

    def _format_blueprint_for_writer(
        self, 
        outline: Dict[str, Any], 
        word_target: int,
        hero_image_url: Optional[str] = None,
        article_images: Optional[List[Dict[str, Any]]] = None
    ) -> str:
        """Translates the structured outline and visual assets into a clear blueprint specification."""
        h1 = outline.get("h1_title", "Thought Leadership Article")
        hook = outline.get("core_angle_and_hook", "")
        reading_time = outline.get("estimated_reading_time_minutes", max(4, word_target // 250))
        takeaways = outline.get("key_takeaways", [])
        sections = outline.get("sections", [])
        cta = outline.get("cta_plan", {})

        blueprint_lines = [
            f"### ARTICLE TITLE: {h1}",
            f"- Target Word Count: {word_target} words (Est. Reading Time: {reading_time} mins)",
            f"- Opening Hook & Strategic Angle: {hook}",
            "",
            "### TOP CALLOUT BLOCK (MUST INCLUDE DIRECTLY BELOW HOOK):",
            "> **Key Takeaways:**"
        ]
        for t in takeaways:
            blueprint_lines.append(f"> - {t}")
        blueprint_lines.append("")

        if hero_image_url:
            blueprint_lines.append("### VISUAL ASSET EMBEDDING (MUST EMBED EXACT MARKDOWN):")
            blueprint_lines.append(f"- Hero Image: ![{h1}]({hero_image_url}) (Embed directly following the Key Takeaways)")
            for img in (article_images or []):
                if img.get("type") in ("section", "content") and img.get("url"):
                    sec_name = img.get("section_heading", "Relevant Section")
                    alt_desc = img.get("alt", sec_name)
                    blueprint_lines.append(f"- Content Visual: ![{alt_desc}]({img['url']}) (Embed within section '{sec_name}')")
            blueprint_lines.append("")

        blueprint_lines.append("### SECTION-BY-SECTION ROADMAP & EXECUTION SPECS:")
        for idx, sec in enumerate(sections, 1):
            heading = sec.get("heading", f"Section {idx}")
            budget = sec.get("target_word_count", word_target // max(1, len(sections)))
            goal = sec.get("section_goal", "")
            subsections = sec.get("subsections", [])
            points = sec.get("detailed_points_to_cover", [])
            data_cits = sec.get("data_and_citations", [])
            elements = sec.get("special_elements", [])
            transition = sec.get("flow_transition", "")

            blueprint_lines.append(f"#### Section {idx}: ## {heading}")
            blueprint_lines.append(f"- **Word Count Budget**: ~{budget} words")
            if goal:
                blueprint_lines.append(f"- **Section Objective / Thesis**: {goal}")
            if subsections:
                blueprint_lines.append(f"- **Planned H3 Subsections**: {', '.join(subsections)}")
            if points:
                blueprint_lines.append("- **Detailed Points & Arguments to Cover (Exhaustively Address All)**:")
                for p in points:
                    blueprint_lines.append(f"  * {p}")
            if data_cits:
                blueprint_lines.append(f"- **Evidence, Benchmarks & Citations**: {'; '.join(data_cits)}")
            if elements:
                blueprint_lines.append(f"- **Required Structural Elements**: {', '.join(elements)}")
            if transition:
                blueprint_lines.append(f"- **Transition Bridge**: {transition}")
            blueprint_lines.append("")

        if cta:
            cta_heading = cta.get("call_to_action_heading", "Conclusion & Next Steps")
            alignment = cta.get("business_alignment", "")
            action = cta.get("target_cta_text", "")
            blueprint_lines.append(f"### CONCLUDING BUSINESS CTA PLAN: ## {cta_heading}")
            if alignment:
                blueprint_lines.append(f"- Strategic Alignment: {alignment}")
            if action:
                blueprint_lines.append(f"- Target Call To Action: {action}")

        return "\n".join(blueprint_lines)

    async def execute(self, state: BlogState) -> Dict[str, Any]:
        business = state.get("business_profile", {})
        domain_key = state.get("industry_domain", "tech")
        strategy = DomainStrategyFactory.get_strategy(domain_key)
        topic = state.get("chosen_topic", "")
        outline = state.get("outline", {})
        research_notes = state.get("research_summary", "")
        word_target = state.get("word_count_target", 2000)
        hero_image_url = state.get("hero_image_url")
        article_images = state.get("article_images", [])
        api_key = state.get("gemini_api_key")
        llm = LLMFactory.get_writer_llm(api_key=api_key, temperature=0.7)

        h1_title = outline.get("h1_title", topic)
        blueprint_text = self._format_blueprint_for_writer(
            outline=outline, 
            word_target=word_target, 
            hero_image_url=hero_image_url, 
            article_images=article_images
        )

        # Build writing prompt from centralized template with exhaustive blueprint
        writer_prompt = LONG_FORM_WRITER_PROMPT.format(
            base_writer_prompt=SYSTEM_BASE_WRITER_PROMPT,
            target_voice_instructions=strategy.target_voice_instructions,
            banned_cliches=", ".join(strategy.banned_cliches),
            business_name=business.get("business_name", "Business"),
            domain=business.get("domain", "business.io"),
            industry_domain=domain_key,
            target_audience=business.get("target_audience", "Industry Practitioners"),
            brand_cta=business.get("brand_cta", "Learn more on our platform"),
            research_notes=research_notes if research_notes else "Incorporate industry benchmarks and standards.",
            outline_blueprint=blueprint_text,
            h1_title=h1_title,
            word_count_target=word_target
        )

        num_sections = len(outline.get("sections", []))
        logger.info(f"[SectionWriter] Generating long-form article for '{topic}' following {num_sections} planned sections (Target: {word_target} words)...")
        
        response = await llm.ainvoke([HumanMessage(content=writer_prompt)])
        draft_markdown = LLMFactory.extract_text_content(response.content).strip()

        # Clean outer markdown fences if the model wrapped the response
        if draft_markdown.startswith("```markdown"):
            draft_markdown = draft_markdown[11:]
        elif draft_markdown.startswith("```"):
            draft_markdown = draft_markdown[3:]
        if draft_markdown.endswith("```"):
            draft_markdown = draft_markdown[:-3]
        draft_markdown = draft_markdown.strip()

        # Enforce domain code block rule: sanitize if non-technical domain
        if not getattr(strategy, "allow_code_blocks", False):
            draft_markdown = self._sanitize_non_technical_markdown(draft_markdown)

        # Fail-safe: ensure hero and content image tags are present in markdown
        draft_markdown = self._inject_missing_images(
            draft_markdown=draft_markdown,
            h1_title=h1_title,
            hero_image_url=hero_image_url,
            article_images=article_images
        )

        word_count = len(draft_markdown.split())
        summary = f"Drafted {word_count} words across {num_sections} blueprint sections using {strategy.domain_name.upper()} strategy"

        return {
            "draft_markdown": draft_markdown,
            f"{self.step_name}_summary": summary
        }

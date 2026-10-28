import re
from typing import Tuple, Optional, Dict, Any
from langchain_core.messages import HumanMessage
from app.core.llm_factory import LLMFactory
from app.domain_engine.factory import DomainStrategyFactory
from app.agents.prompts.surgical_prompts import SURGICAL_REFINEMENT_PROMPT
from app.core.logger import logger

class SurgicalTextEditor:
    """
    Precision editor for locating target sections, sentences, or CTA blocks in Markdown
    and applying surgical AI rewrites without disturbing the rest of the document.
    """

    @staticmethod
    def extract_section(markdown_text: str, section_heading: str) -> Tuple[Optional[str], int, int]:
        """
        Locates an H2 section by title and returns (section_content, start_char_index, end_char_index).
        """
        clean_heading = section_heading.strip().lstrip('#').strip()
        # Pattern to match ## Heading ... up to next ## or end of file
        pattern = rf'(?:^|\n)(##\s+{re.escape(clean_heading)}\b[\s\S]*?)(?=\n##\s+|\Z)'
        match = re.search(pattern, markdown_text)
        if match:
            # Return group 1 and its start and end indices
            return (match.group(1), match.start(1), match.end(1))
        
        # Fuzzy fallback: match if heading is a substring
        lines = markdown_text.split('\n')
        start_line = -1
        end_line = len(lines)
        
        for i, line in enumerate(lines):
            if line.startswith('## ') and clean_heading.lower() in line.lower():
                start_line = i
                break
                
        if start_line != -1:
            for j in range(start_line + 1, len(lines)):
                if lines[j].startswith('## '):
                    end_line = j
                    break
            section_content = '\n'.join(lines[start_line:end_line])
            start_pos = len('\n'.join(lines[:start_line])) + (1 if start_line > 0 else 0)
            end_pos = start_pos + len(section_content)
            return (section_content, start_pos, end_pos)
            
        return (None, -1, -1)

    @staticmethod
    def replace_section(markdown_text: str, section_heading: str, replacement_content: str) -> str:
        """Replaces a targeted H2 section in the markdown document."""
        section_text, start_idx, end_idx = SurgicalTextEditor.extract_section(markdown_text, section_heading)
        if start_idx != -1 and end_idx != -1:
            return markdown_text[:start_idx] + replacement_content.strip() + markdown_text[end_idx:]
        
        # Fallback: append if section was not found
        logger.warning(f"Target section '{section_heading}' not found. Appending replacement content.")
        return markdown_text + "\n\n" + replacement_content.strip()

    @staticmethod
    def replace_selection(markdown_text: str, target_snippet: str, replacement_snippet: str) -> str:
        """Replaces a specific sentence or paragraph."""
        if target_snippet in markdown_text:
            return markdown_text.replace(target_snippet, replacement_snippet, 1)
        
        # Normalize whitespace fallback
        clean_target = re.sub(r'\s+', ' ', target_snippet.strip())
        pattern = re.escape(clean_target).replace(r'\ ', r'\s+')
        match = re.search(pattern, markdown_text)
        if match:
            return markdown_text[:match.start()] + replacement_snippet + markdown_text[match.end():]
            
        logger.warning(f"Target snippet '{target_snippet[:40]}...' not found in text.")
        return markdown_text

    async def execute_surgical_refinement(
        self,
        full_markdown: str,
        scope: str,
        instruction: str,
        business_profile: Dict[str, Any],
        target_heading: Optional[str] = None,
        target_text: Optional[str] = None
    ) -> Tuple[str, str]:
        """
        Executes a targeted LLM rewrite on the selected scope and returns (updated_markdown, change_summary).
        Uses the Gemini API key directly from the business document.
        """
        api_key = business_profile.get("gemini_api_key")
        if not api_key or not str(api_key).strip():
            raise ValueError(
                f"Business '{business_profile.get('business_name', 'Business')}' does not have a Gemini API key. "
                "A business Gemini API key is required for surgical refinement."
            )
        llm = LLMFactory.get_writer_llm(api_key=str(api_key).strip(), temperature=0.4)
        domain_key = business_profile.get("industry_domain", "tech")
        strategy = DomainStrategyFactory.get_strategy(domain_key)
        
        # 1. Determine target block and surrounding context
        target_block = ""
        if scope == "section" and target_heading:
            extracted, _, _ = self.extract_section(full_markdown, target_heading)
            target_block = extracted or target_heading
        elif scope == "selection" and target_text:
            target_block = target_text
        elif scope == "cta":
            # Extract final block
            blocks = full_markdown.strip().split('\n\n')
            target_block = blocks[-1] if blocks else full_markdown
        else:
            target_block = full_markdown

        # 2. Build prompt with full article context
        prompt = SURGICAL_REFINEMENT_PROMPT.format(
            business_name=business_profile.get("business_name", "Business"),
            industry_domain=domain_key,
            brand_tone=business_profile.get("brand_tone", strategy.target_voice_instructions),
            surrounding_context=full_markdown,
            target_text=target_block,
            instruction=instruction
        )

        logger.info(f"[SurgicalEditor] Executing scope='{scope}' refinement with prompt: '{instruction[:60]}...'")
        response = await llm.ainvoke([HumanMessage(content=prompt)])
        rewritten_slice = LLMFactory.extract_text_content(response.content).strip()

        # Clean markdown code fences if wrapped by the model
        if rewritten_slice.startswith("```markdown"):
            rewritten_slice = rewritten_slice[11:]
        elif rewritten_slice.startswith("```"):
            rewritten_slice = rewritten_slice[3:]
        if rewritten_slice.endswith("```"):
            rewritten_slice = rewritten_slice[:-3]
        rewritten_slice = rewritten_slice.strip()

        # Enforce domain code block rule: sanitize if non-technical domain
        if not getattr(strategy, "allow_code_blocks", False):
            def unwrap_code(match):
                inner = match.group(1).strip()
                return f"\n\n{inner}\n\n"
            rewritten_slice = re.sub(r'```(?:[a-zA-Z0-9_-]+)?\s*\n([\s\S]*?)\n```', unwrap_code, rewritten_slice)
            rewritten_slice = re.sub(r'```', '', rewritten_slice)

        # 3. Splice rewritten slice back into the document
        if scope == "section" and target_heading:
            updated_markdown = self.replace_section(full_markdown, target_heading, rewritten_slice)
            summary = f"Refined section '{target_heading}': {instruction[:50]}"
        elif scope == "selection" and target_text:
            updated_markdown = self.replace_selection(full_markdown, target_text, rewritten_slice)
            summary = f"Refined selected text: {instruction[:50]}"
        elif scope == "cta":
            blocks = full_markdown.strip().split('\n\n')
            if blocks:
                blocks[-1] = rewritten_slice
                updated_markdown = '\n\n'.join(blocks)
            else:
                updated_markdown = rewritten_slice
            summary = f"Customized CTA: {instruction[:50]}"
        else:
            updated_markdown = rewritten_slice
            summary = f"Updated content: {instruction[:50]}"

        return (updated_markdown, summary)

surgical_editor = SurgicalTextEditor()

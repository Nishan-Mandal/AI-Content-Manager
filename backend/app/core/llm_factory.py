from typing import Any, Optional
from langchain_google_genai import ChatGoogleGenerativeAI
from app.config import settings
from app.core.logger import logger

class LLMFactory:
    """
    Factory for instantiating configured Google Gemini LLMs with centralized retry configuration.
    Strictly requires a per-business Gemini API key.
    """
    DEFAULT_MAX_RETRIES: int = 3
    
    @classmethod
    def get_writer_llm(
        cls,
        api_key: str,
        temperature: float = 0.7,
        max_retries: int = DEFAULT_MAX_RETRIES
    ) -> ChatGoogleGenerativeAI:
        if not api_key or not api_key.strip():
            raise ValueError("Gemini API key is required. A valid business Gemini API key must be provided.")
        logger.debug(f"Instantiating Writer LLM: {settings.GEMINI_WRITER_MODEL} (temp={temperature}, max_retries={max_retries})")
        return ChatGoogleGenerativeAI(
            model=settings.GEMINI_WRITER_MODEL,
            google_api_key=api_key.strip(),
            temperature=temperature,
            max_retries=max_retries,
        )

    @classmethod
    def get_outline_llm(
        cls,
        api_key: str,
        temperature: float = 0.3,
        max_retries: int = DEFAULT_MAX_RETRIES
    ) -> ChatGoogleGenerativeAI:
        if not api_key or not api_key.strip():
            raise ValueError("Gemini API key is required. A valid business Gemini API key must be provided.")
        logger.debug(f"Instantiating Outliner LLM: {settings.GEMINI_OUTLINE_MODEL} (temp={temperature}, max_retries={max_retries})")
        return ChatGoogleGenerativeAI(
            model=settings.GEMINI_OUTLINE_MODEL,
            google_api_key=api_key.strip(),
            temperature=temperature,
            max_retries=max_retries,
        )

    @classmethod
    def get_reviewer_llm(
        cls,
        api_key: str,
        temperature: float = 0.1,
        max_retries: int = DEFAULT_MAX_RETRIES
    ) -> ChatGoogleGenerativeAI:
        if not api_key or not api_key.strip():
            raise ValueError("Gemini API key is required. A valid business Gemini API key must be provided.")
        logger.debug(f"Instantiating Reviewer LLM: {settings.GEMINI_REVIEW_MODEL} (temp={temperature}, max_retries={max_retries})")
        return ChatGoogleGenerativeAI(
            model=settings.GEMINI_REVIEW_MODEL,
            google_api_key=api_key.strip(),
            temperature=temperature,
            max_retries=max_retries,
        )

    @staticmethod
    def extract_text_content(content: Any) -> str:
        """
        Extracts clean plain-text string from LLM message content.
        Handles both raw string outputs and structured list-of-dicts outputs (e.g. from Google GenAI SDK).
        """
        if isinstance(content, str):
            return content
        if isinstance(content, list):
            parts = []
            for part in content:
                if isinstance(part, str):
                    parts.append(part)
                elif isinstance(part, dict) and "text" in part:
                    parts.append(part["text"])
                elif hasattr(part, "text"):
                    parts.append(str(part.text))
                else:
                    parts.append(str(part))
            return "".join(parts)
        return str(content) if content is not None else ""

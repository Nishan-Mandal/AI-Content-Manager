import re
import unicodedata
from typing import List, Dict, Any, Optional

class MarkdownSyncEngine:
    """
    Utilities for calculating reading times and generating clean URL slugs.
    """

    @staticmethod
    def calculate_reading_time(text: str, words_per_minute: int = 220) -> int:
        """Estimates reading time in minutes based on word count."""
        words = len(re.findall(r"\w+", text))
        minutes = max(1, round(words / words_per_minute))
        return minutes

    @staticmethod
    def generate_slug(text: str) -> str:
        """Converts text/title to a clean URL slug."""
        text = unicodedata.normalize('NFKD', text).encode('ascii', 'ignore').decode('utf-8')
        text = re.sub(r'[^\w\s-]', '', text).strip().lower()
        return re.sub(r'[-\s]+', '-', text)

markdown_sync = MarkdownSyncEngine()

from typing import List
from app.domain_engine.base_strategy import BaseDomainStrategy

class D2CStrategy(BaseDomainStrategy):
    @property
    def domain_name(self) -> str:
        return "d2c"

    @property
    def target_voice_instructions(self) -> str:
        return (
            "Voice: Modern Lifestyle Editor, Authentic Local Curator & Trusted City Insider. "
            "Tone: Warm, engaging, relatable, honest, and benefit-focused. "
            "For local recommendations and guides, celebrate genuine local excellence, profile standout spots with vivid flavor and practical details (pricing, atmosphere, specialties), and help the reader discover the best choices without unnecessary jargon or fear-mongering."
        )

    @property
    def banned_cliches(self) -> List[str]:
        return [
            "in today's busy world", "look no further", "without further ado", "must-have essential",
            "take your lifestyle to the next level", "unlock your best self"
        ]

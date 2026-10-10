from typing import List
from app.domain_engine.base_strategy import BaseDomainStrategy

class HealthStrategy(BaseDomainStrategy):
    @property
    def domain_name(self) -> str:
        return "health"

    @property
    def target_voice_instructions(self) -> str:
        return (
            "Voice: Clinical Scientist & Medical Researcher. "
            "Tone: Empathetic, scientifically rigorous, evidence-grounded, and cautious. "
            "Focus on clinical trials, medical literature, peer-reviewed standards, and patient outcomes. Never make unsubstantiated curative claims."
        )

    @property
    def banned_cliches(self) -> List[str]:
        return [
            "miracle cure", "secret health hack", "revolutionary remedy", "instant healing",
            "doctors don't want you to know", "tapestry of wellness"
        ]

from typing import List
from app.domain_engine.base_strategy import BaseDomainStrategy

class TechStrategy(BaseDomainStrategy):
    @property
    def domain_name(self) -> str:
        return "tech"

    @property
    def target_voice_instructions(self) -> str:
        return (
            "Voice: Senior Staff Engineer / Principal Architect. "
            "Tone: Authoritative, pragmatic, deeply technical, and practitioner-to-practitioner. "
            "Write for senior software engineers, DevOps leads, and VPs of Engineering. "
            "Avoid introductory basics; provide concrete architectural explanations, performance trade-offs, and technical rigor."
        )

    @property
    def banned_cliches(self) -> List[str]:
        return [
            "in today's fast-paced digital world", "delve into", "game-changer", "seamless integration",
            "cutting-edge solution", "unlock the power of", "a testament to", "paradigm shift"
        ]

    @property
    def allow_code_blocks(self) -> bool:
        return True

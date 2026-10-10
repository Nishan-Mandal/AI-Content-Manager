from typing import List
from app.domain_engine.base_strategy import BaseDomainStrategy

class B2BStrategy(BaseDomainStrategy):
    @property
    def domain_name(self) -> str:
        return "b2b_saas"

    @property
    def target_voice_instructions(self) -> str:
        return (
            "Voice: Management Consultant & Enterprise Growth Executive (McKinsey / Gartner style). "
            "Tone: Strategic, ROI-centric, leadership-oriented, and framework-driven. "
            "Address executive priorities: scaling efficiency, team productivity, total cost of ownership (TCO), and operational maturity."
        )

    @property
    def banned_cliches(self) -> List[str]:
        return [
            "in today's competitive landscape", "synergy", "game-changing SaaS", "unlock growth",
            "supercharge your pipeline", "a testament to innovation"
        ]

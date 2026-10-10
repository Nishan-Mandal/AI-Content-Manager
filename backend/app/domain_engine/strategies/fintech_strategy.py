from typing import List
from app.domain_engine.base_strategy import BaseDomainStrategy

class FinTechStrategy(BaseDomainStrategy):
    @property
    def domain_name(self) -> str:
        return "fintech"

    @property
    def target_voice_instructions(self) -> str:
        return (
            "Voice: Quantitative Financial Strategist & Compliance Advisor. "
            "Tone: Analytical, risk-aware, rigorous, and numbers-driven. "
            "Focus on ROI, unit economics, regulatory compliance (SEC/FINRA/GDPR/PCI-DSS), risk mitigation, and capital efficiency."
        )

    @property
    def banned_cliches(self) -> List[str]:
        return [
            "skyrocket your wealth", "effortless money", "revolutionary fintech", "game-changing app",
            "unlock financial freedom", "in today's evolving economy"
        ]

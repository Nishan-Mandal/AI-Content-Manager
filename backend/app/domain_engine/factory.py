from typing import Dict, Type
from app.domain_engine.base_strategy import BaseDomainStrategy
from app.domain_engine.strategies.tech_strategy import TechStrategy
from app.domain_engine.strategies.fintech_strategy import FinTechStrategy
from app.domain_engine.strategies.health_strategy import HealthStrategy
from app.domain_engine.strategies.b2b_strategy import B2BStrategy
from app.domain_engine.strategies.d2c_strategy import D2CStrategy
from app.core.logger import logger

class DomainStrategyFactory:
    """
    Factory creating domain-specific strategy instances based on registered business profiles.
    """
    _strategies: Dict[str, Type[BaseDomainStrategy]] = {
        "tech": TechStrategy,
        "devops_tech": TechStrategy,
        "fintech": FinTechStrategy,
        "finance": FinTechStrategy,
        "health": HealthStrategy,
        "healthcare": HealthStrategy,
        "medtech": HealthStrategy,
        "b2b": B2BStrategy,
        "b2b_saas": B2BStrategy,
        "saas": B2BStrategy,
        "d2c": D2CStrategy,
        "lifestyle": D2CStrategy,
        "ecommerce": D2CStrategy,
    }

    @classmethod
    def get_strategy(cls, domain_key: str) -> BaseDomainStrategy:
        cleaned_key = (domain_key or "tech").strip().lower()
        strategy_class = cls._strategies.get(cleaned_key, TechStrategy)
        logger.debug(f"[DomainStrategyFactory] Selected strategy: {strategy_class.__name__} for key '{domain_key}'")
        return strategy_class()

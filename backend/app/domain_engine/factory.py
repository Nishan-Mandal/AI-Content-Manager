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
        # Technical & Engineering
        "tech": TechStrategy,
        "devops_tech": TechStrategy,
        "software": TechStrategy,
        "devops": TechStrategy,
        "cloud": TechStrategy,
        "engineering": TechStrategy,
        "ai": TechStrategy,
        "data": TechStrategy,
        
        # FinTech & Finance
        "fintech": FinTechStrategy,
        "finance": FinTechStrategy,
        "banking": FinTechStrategy,
        "crypto": FinTechStrategy,
        "insurance": FinTechStrategy,
        
        # Healthcare & Medical
        "health": HealthStrategy,
        "healthcare": HealthStrategy,
        "medtech": HealthStrategy,
        "biotech": HealthStrategy,
        "pharma": HealthStrategy,
        "wellness": HealthStrategy,
        
        # B2B & Enterprise
        "b2b": B2BStrategy,
        "b2b_saas": B2BStrategy,
        "saas": B2BStrategy,
        "enterprise": B2BStrategy,
        "consulting": B2BStrategy,
        "professional_services": B2BStrategy,
        "legal": B2BStrategy,
        "education": B2BStrategy,
        
        # Consumer, D2C, Retail & Local Services
        "d2c": D2CStrategy,
        "lifestyle": D2CStrategy,
        "ecommerce": D2CStrategy,
        "retail": D2CStrategy,
        "services": D2CStrategy,
        "local_services": D2CStrategy,
        "hospitality": D2CStrategy,
        "food": D2CStrategy,
    }

    @classmethod
    def get_strategy(cls, domain_key: str) -> BaseDomainStrategy:
        cleaned_key = (domain_key or "b2b").strip().lower()
        # Safe fallback: default to B2BStrategy (which forbids code blocks) if unrecognized
        strategy_class = cls._strategies.get(cleaned_key, B2BStrategy)
        logger.debug(f"[DomainStrategyFactory] Selected strategy: {strategy_class.__name__} for key '{domain_key}'")
        return strategy_class()

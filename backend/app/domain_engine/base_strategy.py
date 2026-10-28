from abc import ABC, abstractmethod
from typing import List

class BaseDomainStrategy(ABC):
    """
    Abstract Strategy class defining domain writing voice, tone calibration,
    and banned clichés.
    """

    @property
    @abstractmethod
    def domain_name(self) -> str:
        """Domain key identifier."""
        pass

    @property
    @abstractmethod
    def target_voice_instructions(self) -> str:
        """Specific editorial instructions for tone, perspective, and technical depth."""
        pass

    @property
    @abstractmethod
    def banned_cliches(self) -> List[str]:
        """List of domain-specific fluff and robotic phrases to ban."""
        pass

    @property
    def allow_code_blocks(self) -> bool:
        """
        Whether markdown code fences (```) and CLI/programming syntax are permitted.
        Defaults to False to prevent codeblock pollution in non-technical articles.
        """
        return False

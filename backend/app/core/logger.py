import sys
from loguru import logger
from app.config import settings

# Configure Loguru
logger.remove()

log_format = (
    "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | "
    "<level>{level: <8}</level> | "
    "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - "
    "<level>{message}</level>"
)

logger.add(
    sys.stdout,
    format=log_format,
    level="DEBUG" if settings.DEBUG else "INFO",
    colorize=True,
)

logger.add(
    "logs/app_{time:YYYY-MM-DD}.log",
    rotation="500 MB",
    retention="10 days",
    level="INFO",
    compression="zip"
)

__all__ = ["logger"]

import os
from typing import Optional
from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict

# Load .env into os.environ
ENV_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), ".env")
load_dotenv(ENV_PATH)

class Settings(BaseSettings):
    # Server Configuration
    APP_NAME: str
    APP_VERSION: Optional[str] = None
    APP_ENV: str
    PORT: int = 8080
    DEBUG: Optional[bool] = None
    SERVER_BASE_URL: str = "https://needmet-blog-engine-772739477079.us-central1.run.app"

    # LangSmith Tracing & Observability
    LANGCHAIN_TRACING_V2: Optional[bool] = None
    LANGCHAIN_ENDPOINT: Optional[str] = None
    LANGCHAIN_API_KEY: Optional[str] = None
    LANGCHAIN_PROJECT: Optional[str] = None

    # Google Gemini Models (API key is strictly provided per-business)
    GOOGLE_API_KEY: Optional[str] = None
    GEMINI_WRITER_MODEL: str
    GEMINI_OUTLINE_MODEL: str
    GEMINI_REVIEW_MODEL: str

    # Live Search & Images Provider ('serper' | 'serpapi')
    SEARCH_PROVIDER: str = "serpapi"
    SERPER_API_KEY: Optional[str] = None
    SERPAPI_API_KEY: Optional[str] = None
    ENABLE_IMAGE_SEARCH: bool = True

    # AI Image Generation Configuration
    IMAGEN_MODEL: str = "gemini-3.1-flash-lite-image"
    IMAGEN_FALLBACK_MODEL: str = "gemini-2.5-flash-image"
    ENABLE_IMAGE_GENERATION: bool = True

    # Firebase Admin Configuration
    FIREBASE_PROJECT_ID: Optional[str] = None
    FIREBASE_STORAGE_BUCKET: Optional[str] = None
    FIREBASE_CREDENTIALS_PATH: Optional[str] = None

    model_config = SettingsConfigDict(
        env_file=ENV_PATH,
        env_file_encoding="utf-8",
        extra="ignore"
    )

settings = Settings()


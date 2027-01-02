from pathlib import Path
from pydantic_settings import BaseSettings
from typing import List, Optional

BACKEND_DIR = Path(__file__).resolve().parents[2]

class Settings(BaseSettings):
    PROJECT_NAME: str = "AI-Powered LMS"
    API_V1_STR: str = "/api/v1"
    
    # Database
    POSTGRES_SERVER: str = "localhost"
    POSTGRES_USER: str = "jieru_0901"
    POSTGRES_PASSWORD: str = ""
    POSTGRES_DB: str = "lms_db"
    SQLALCHEMY_DATABASE_URI: Optional[str] = None

    # Security
    SECRET_KEY: str = "YOUR_SUPER_SECRET_KEY_CHANGE_IN_PRODUCTION"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 43200  # 30 days

    # Runs submitted Python code on this machine WITHOUT a sandbox.
    # Only turn on for local development, never on a public server.
    ENABLE_CODE_EXECUTION: bool = False

    # Where files uploaded to a course are kept
    COURSE_MATERIALS_DIR: str = str(BACKEND_DIR / "uploads" / "course_materials")
    # Where files from the lecturer upload page are kept
    LECTURER_MATERIALS_DIR: str = str(BACKEND_DIR / "media" / "lecturer_materials")

    # AI / LLM settings
    # OpenAI (legacy - can be removed)
    OPENAI_API_KEY: Optional[str] = None
    USE_OPENAI_TUTOR: bool = False
    USE_OPENAI_EMBEDDINGS: bool = False
    
    # HuggingFace (primary - recommended)
    HUGGINGFACE_API_TOKEN: Optional[str] = None
    HUGGINGFACE_MODEL: str = "Qwen/Qwen2.5-72B-Instruct"
    USE_HUGGINGFACE_TUTOR: bool = True

    # Google Gemini (disabled by default - quota issues on free tier)
    GEMINI_API_KEY: Optional[str] = None
    GEMINI_MODEL: str = "gemini-2.0-flash"
    USE_GEMINI_TUTOR: bool = False
    
    # General AI settings
    AI_TUTOR_MODEL: str = "gpt-3.5-turbo"  # Fallback/legacy
    EMBEDDING_MODEL_NAME: str = "local_fast"
    BACKEND_CORS_ORIGINS: List[str] = []
    
    # Crawler API keys
    YOUTUBE_API_KEY: Optional[str] = None
    GITHUB_ACCESS_TOKEN: Optional[str] = None

    class Config:
        case_sensitive = True
        env_file = ".env"

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Check for DATABASE_URL first (Fly.io/Heroku style)
        import os
        database_url = os.getenv("DATABASE_URL")
        if database_url:
            self.SQLALCHEMY_DATABASE_URI = database_url
        elif not self.SQLALCHEMY_DATABASE_URI:
            self.SQLALCHEMY_DATABASE_URI = f"postgresql://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}@{self.POSTGRES_SERVER}/{self.POSTGRES_DB}"
        self.SQLALCHEMY_DATABASE_URI = self._use_psycopg2_driver(self.SQLALCHEMY_DATABASE_URI)

    @staticmethod
    def _use_psycopg2_driver(url: str) -> str:
        """
        Make Postgres URLs use the installed psycopg2 driver.

        SQLAlchemy 2.1+ maps a plain postgresql:// URL to psycopg (v3), which is not
        installed. Fly.io and Supabase also hand out postgres:// URLs, which SQLAlchemy
        rejects. URLs that already name a driver are left alone.
        """
        for prefix in ("postgres://", "postgresql://"):
            if url.startswith(prefix):
                return "postgresql+psycopg2://" + url[len(prefix):]
        return url

settings = Settings()

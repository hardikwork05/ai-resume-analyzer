from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration loaded from environment variables.

    This keeps secrets and deployment-specific values out of the codebase.
    """

    app_name: str = "AI Resume Analyzer"
    app_env: str = "development"
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    secret_key: str = "change-me"
    access_token_expire_minutes: int = 60
    mongodb_uri: str = "mongodb://localhost:27017"
    mongodb_db: str = "resume_analyzer"
    redis_url: str = "redis://localhost:6379/0"
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    openai_embedding_model: str = "text-embedding-3-small"
    faiss_index_path: str = "./data/faiss.index"
    celery_broker_url: str = "redis://localhost:6379/1"
    celery_result_backend: str = "redis://localhost:6379/2"

    #: Comma-separated origins allowed to call this API from a browser.
    cors_origins: str = "http://localhost:5180,http://localhost:5173"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance to avoid repeated environment parsing."""
    return Settings()


settings = get_settings()

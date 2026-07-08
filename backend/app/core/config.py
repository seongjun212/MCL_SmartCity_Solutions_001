"""환경 변수 기반 애플리케이션 설정."""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


ROOT_ENV_FILE = Path(__file__).resolve().parents[3] / ".env"


class Settings(BaseSettings):
    """PoC 실행에 필요한 최소 설정."""

    app_name: str = "횡성군 아이키움 생활 플랫폼 API"
    database_url: str
    cors_origins: list[str] = [
        "http://localhost:5173",
        "http://localhost:8081",
        "http://127.0.0.1:8081",
        "http://localhost:19006",
        "http://127.0.0.1:19006",
    ]

    model_config = SettingsConfigDict(env_file=ROOT_ENV_FILE, extra="ignore")


settings = Settings()

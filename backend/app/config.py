import secrets
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict
from ml_pipeline.config import ROOT


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")
    app_env: str = "development"
    database_url: str = "sqlite:///./data/fraud_monitoring.db"
    jwt_secret: str = ""
    access_token_minutes: int = 30
    allowed_origins: list[str] = ["http://127.0.0.1:5173", "http://localhost:5173"]
    max_upload_mb: int = 20
    admin_email: str = "admin@vaultguard.local"
    admin_password: str = ""
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.1-flash-lite"
    gemini_timeout_seconds: float = 45.0


@lru_cache
def get_settings():
    settings = Settings()
    if (
        not settings.jwt_secret
        or len(settings.jwt_secret) < 32
        or settings.jwt_secret.startswith("REPLACE")
    ):
        if settings.app_env == "production":
            raise RuntimeError("Production cần JWT_SECRET ngẫu nhiên ít nhất 32 ký tự.")
        # Development không lưu secret vào source và không dùng giá trị mặc định cố định.
        settings.jwt_secret = secrets.token_urlsafe(48)
    return settings

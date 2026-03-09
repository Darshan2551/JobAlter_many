"""
Application configuration using Pydantic Settings.
All values are read from environment variables or .env file.
"""
from pydantic_settings import BaseSettings
from functools import lru_cache
from typing import List


class Settings(BaseSettings):
    # ── Database ──────────────────────────────────────────────────────────────
    DATABASE_URL: str = "postgresql+asyncpg://jobhunter:jobhunter123@localhost:5432/jobhunter_db"
    SYNC_DATABASE_URL: str = "postgresql://jobhunter:jobhunter123@localhost:5432/jobhunter_db"

    # ── Redis ─────────────────────────────────────────────────────────────────
    REDIS_URL: str = "redis://localhost:6379/0"

    # ── App ───────────────────────────────────────────────────────────────────
    SECRET_KEY: str = "change-this-secret-key"
    DEBUG: bool = True
    ALLOWED_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"

    # ── Telegram ──────────────────────────────────────────────────────────────
    TELEGRAM_BOT_TOKEN: str = ""
    TELEGRAM_CHAT_ID: str = ""

    # ── User Profile ──────────────────────────────────────────────────────────
    USER_NAME: str = "Darshan T"
    USER_LOCATION: str = "Karnataka, India"
    USER_PREFERRED_ROLES: str = "Python Developer,Backend Developer,FastAPI Developer,AI Engineer,Computer Vision Engineer,Full Stack Developer"
    USER_SKILLS: str = "Python,FastAPI,Node.js,Express.js,React,PHP,MySQL,MongoDB,OpenCV,MediaPipe,TensorFlow,LangChain,REST APIs,IoT"

    # ── Job Sniper ────────────────────────────────────────────────────────────
    SCRAPE_INTERVAL_SECONDS: int = 300
    HIGH_MATCH_ALERT_THRESHOLD: int = 80
    HIGH_PRIORITY_THRESHOLD: int = 75

    # ── Daily Digest ──────────────────────────────────────────────────────────
    DAILY_DIGEST_HOUR_UTC: int = 3
    DAILY_DIGEST_MINUTE_UTC: int = 30

    @property
    def allowed_origins_list(self) -> List[str]:
        return [o.strip() for o in self.ALLOWED_ORIGINS.split(",")]

    @property
    def user_skills_list(self) -> List[str]:
        return [s.strip().lower() for s in self.USER_SKILLS.split(",")]

    @property
    def user_preferred_roles_list(self) -> List[str]:
        return [r.strip().lower() for r in self.USER_PREFERRED_ROLES.split(",")]

    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

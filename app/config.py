"""Application configuration loaded from environment variables."""

import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    PROJECT_NAME: str = "Ticket Management System API"
    PROJECT_VERSION: str = "1.0.0"
    PROJECT_DESCRIPTION: str = (
        "A full-featured Ticket Management System with authentication, "
        "role-based access control, and an AI-powered ticket assistant."
    )

    # Database
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./tickets.db")

    # JWT
    SECRET_KEY: str = os.getenv(
        "SECRET_KEY", "fallback-secret-key-not-for-production"
    )
    ALGORITHM: str = os.getenv("ALGORITHM", "HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(
        os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60")
    )

    # App
    APP_ENV: str = os.getenv("APP_ENV", "development")
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")

    # Optional AI
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")


settings = Settings()
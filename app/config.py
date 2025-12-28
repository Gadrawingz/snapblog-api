"""
Application Configuration

This file reads settings from .env file and makes them available
throughout the application.

THEORY:
- Pydantic Settings automatically reads .env file
- Type hints (str, bool, int) provide validation
- Default values used if .env is missing values
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Application settings loaded from .env file

    Example:
        settings = Settings()
        print(settings.DATABASE_URL)  # Outputs database URL
    """

    # Application
    APP_NAME: str = "SnapBlog API"
    DEBUG: bool = True

    # Database
    DATABASE_URL: str

    # Security
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    # File Upload
    UPLOAD_DIR: str = "uploads"
    MAX_FILE_SIZE: int = 5242880  # 5MB in bytes
    ALLOWED_IMAGE_TYPES: str = "image/jpeg,image/png,image/webp"

    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=True
    )


# Create global settings instance
# This is imported by other files: from app.config import settings
settings = Settings()

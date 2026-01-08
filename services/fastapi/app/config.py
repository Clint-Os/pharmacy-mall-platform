"""
FastAPI Configuration Settings
"""

import os
from typing import Optional
from pydantic_settings import BaseSettings
from pydantic import Field, validator


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""

    # App
    APP_NAME: str = "Pharmacy Mall API"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = Field(default="development", env="ENVIRONMENT")
    DEBUG: bool = Field(default=True, env="DEBUG")

    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # Database
    DATABASE_URL: str = Field(..., env="DATABASE_URL")
    DATABASE_POOL_SIZE: int = 10
    DATABASE_MAX_OVERFLOW: int = 20

    # Redis
    REDIS_URL: str = Field(..., env="REDIS_URL")

    # JWT Authentication
    JWT_SECRET_KEY: str = Field(..., env="JWT_SECRET_KEY")
    JWT_ALGORITHM: str = Field(default="HS256", env="JWT_ALGORITHM")
    JWT_EXPIRATION_MINUTES: int = Field(default=1440, env="JWT_EXPIRATION_MINUTES")  # 24 hours

    # MinIO/S3
    MINIO_ENDPOINT: str = Field(..., env="MINIO_ENDPOINT")
    MINIO_ACCESS_KEY: str = Field(..., env="MINIO_ACCESS_KEY")
    MINIO_SECRET_KEY: str = Field(..., env="MINIO_SECRET_KEY")
    MINIO_BUCKET_NAME: str = "pharmacy-mall"
    MINIO_USE_SSL: bool = False

    # CORS
    CORS_ORIGINS: list[str] = [
        "http://localhost:3000",
        "http://localhost:8000",
        "http://localhost:8001",
    ]

    # API Settings
    API_V1_PREFIX: str = "/api/v1"
    MAX_PAGE_SIZE: int = 100
    DEFAULT_PAGE_SIZE: int = 50

    # File Upload
    MAX_UPLOAD_SIZE: int = 10 * 1024 * 1024  # 10 MB
    ALLOWED_IMAGE_EXTENSIONS: set = {".jpg", ".jpeg", ".png", ".pdf"}

    # Prescription Settings
    PRESCRIPTION_EXPIRY_DAYS: int = 180  # 6 months
    PRESCRIPTION_BUCKET: str = "prescriptions"

    # GPS/Geospatial Settings
    DEFAULT_SEARCH_RADIUS_KM: float = 10.0
    MAX_SEARCH_RADIUS_KM: float = 50.0
    GEO_CACHE_TTL: int = 300  # 5 minutes

    # Celery
    CELERY_BROKER_URL: str = Field(..., env="REDIS_URL")
    CELERY_RESULT_BACKEND: str = Field(..., env="REDIS_URL")

    # External Services
    EMA_API_URL: Optional[str] = Field(default=None, env="EMA_API_URL")
    EMA_API_KEY: Optional[str] = Field(default=None, env="EMA_API_KEY")

    # Sentry (Error Tracking)
    SENTRY_DSN: Optional[str] = Field(default=None, env="SENTRY_DSN")

    # Rate Limiting
    RATE_LIMIT_PER_MINUTE: int = 60

    @validator("CORS_ORIGINS", pre=True)
    def parse_cors_origins(cls, v):
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",")]
        return v

    class Config:
        env_file = ".env"
        case_sensitive = True


# Create global settings instance
settings = Settings()

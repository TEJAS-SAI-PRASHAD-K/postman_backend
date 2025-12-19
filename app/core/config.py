"""
Application configuration using Pydantic Settings.
All secrets loaded from environment variables.
"""
from functools import lru_cache
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # Application
    APP_NAME: str = "Postman Companion API"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    
    # Database
    DATABASE_URL: str = "postgresql://postgres:postgres@localhost:5432/postman_db"
    
    # JWT Configuration
    JWT_SECRET_KEY: str  # Must be set via environment
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 480  # 8 hours for a delivery shift
    
    # Redis (optional caching)
    REDIS_URL: Optional[str] = None
    
    # Location tracking
    LOCATION_UPDATE_INTERVAL_SECONDS: int = 30
    MAX_LOCATION_HISTORY_HOURS: int = 24
    
    # Route optimization
    GOOGLE_MAPS_API_KEY: Optional[str] = None  # Optional for advanced routing
    
    # File storage for PoD photos
    UPLOAD_DIR: str = "./uploads"
    MAX_UPLOAD_SIZE_MB: int = 5
    
    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    """Cached settings instance."""
    return Settings()

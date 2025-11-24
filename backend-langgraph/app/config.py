"""Application configuration."""
from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    """Application settings."""
    
    # Server
    PORT: int = 8000
    HOST: str = "0.0.0.0"
    ENVIRONMENT: str = "development"
    
    # MongoDB
    MONGODB_URI: str = "mongodb://localhost:27017/ai-weather-chatbot"
    
    # API Keys
    OPENAI_API_KEY: str = ""
    GEMINI_API_KEY: str = ""
    OPENWEATHER_API_KEY: str = ""
    
    # CORS
    CORS_ORIGINS: str = "http://localhost:3000,https://ai-weather-frontend-*.run.app,*"
    
    # JWT
    JWT_SECRET: str = "your-secret-key-change-in-production"
    
    # LLM Settings
    LLM_MODEL: str = "gpt-4o-mini"  # or "gpt-3.5-turbo" for cheaper option
    LLM_TEMPERATURE: float = 0.7
    LLM_MAX_TOKENS: int = 1000
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True
        extra = "allow"  # Allow extra fields from .env file
    
    @property
    def cors_origins_list(self) -> List[str]:
        """Parse CORS origins."""
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",")]


settings = Settings()


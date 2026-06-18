from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

class Settings(BaseSettings):
    DATABASE_URL: str = Field(default="postgresql://user:password@localhost:5432/app_db")
    REDIS_URL: str = Field(default="redis://localhost:6379/0")
    GEMINI_API_KEY: str = Field(default="")

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

settings = Settings()

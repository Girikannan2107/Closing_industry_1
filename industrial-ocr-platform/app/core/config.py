# app/core/config.py
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    PROJECT_NAME: str = "Industrial OCR Platform"
    API_V1_STR: str = "/api/v1"
    DEBUG: bool = True

    MONGO_URL: str = "mongodb+srv://girikannan:Giri10@cluster0.eyxtxin.mongodb.net/?appName=Cluster0"
    MONGO_DB_NAME: str = "industrial_ocr"

    REDIS_URL: str = "redis://localhost:6379/0"
    CELERY_BROKER_URL: str = "redis://localhost:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/0"

    # Local AI Configuration
    OLLAMA_URL: str = "http://localhost:11434/api/generate"
    OLLAMA_MODEL: str = "llama3.2-vision" # Updated to Llama 3.2

    UPLOAD_DIR: str = "./storage/uploads"
    OUTPUT_DIR: str = "./storage/outputs"

    model_config = SettingsConfigDict(
        env_file=".env", 
        env_file_encoding="utf-8",
        extra="ignore"
    )

settings = Settings()
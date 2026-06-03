import os
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict
from dotenv import load_dotenv

# 1. EXPLICITLY FORCE PYTHON TO LOAD THE .ENV FILE
# This bypasses Pydantic's internal file reader and injects the variables directly into the OS
load_dotenv()

class Settings(BaseSettings):
    PROJECT_NAME: str = "Industrial OCR Platform"
    API_V1_STR: str = "/api/v1"
    DEBUG: bool = True
    
    # CORS
    BACKEND_CORS_ORIGINS: List[str] = ["*"] 
    
    # MongoDB
    MONGO_URL: str
    MONGO_DB_NAME: str
    
    # Redis / Celery
    REDIS_URL: str
    CELERY_BROKER_URL: str
    CELERY_RESULT_BACKEND: str
    
    # Storage Paths
    UPLOAD_DIR: str
    OUTPUT_DIR: str

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

# Instantiate settings to be imported across the app
settings = Settings()

# Ensure storage directories exist at startup
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
os.makedirs(settings.OUTPUT_DIR, exist_ok=True)
from pymongo import MongoClient
from app.core.config import settings

def get_sync_mongo_db():
    """Provides a synchronous MongoClient instance for blocking workers."""
    client = MongoClient(settings.MONGO_URL, serverSelectionTimeoutMS=5000)
    return client[settings.MONGO_DB_NAME]

from motor.motor_asyncio import AsyncIOMotorClient
from app.core.config import settings
from app.core.logger import logger

class DatabaseManager:
    """Manages the asynchronous MongoDB connection pool."""
    client: AsyncIOMotorClient = None
    db = None

# Global instance to be imported across the app
db_manager = DatabaseManager()

async def connect_to_mongo():
    """Establish connection to MongoDB (Atlas or Local) on startup."""
    logger.info("Attempting to connect to MongoDB...")
    try:
        # Initialize the Async client
        db_manager.client = AsyncIOMotorClient(settings.MONGO_URL)
        # Select the database
        db_manager.db = db_manager.client[settings.MONGO_DB_NAME]
        
        # Ping the database to verify the connection is alive
        await db_manager.client.admin.command('ping')
        logger.info(f"Successfully connected to MongoDB Database: {settings.MONGO_DB_NAME}!")
    
    except Exception as e:
        logger.error(f"CRITICAL: Failed to connect to MongoDB: {e}")
        raise e

async def close_mongo_connection():
    """Close the MongoDB connection pool on shutdown."""
    logger.info("Closing MongoDB connection...")
    if db_manager.client:
        db_manager.client.close()
        logger.info("MongoDB connection gracefully closed.")
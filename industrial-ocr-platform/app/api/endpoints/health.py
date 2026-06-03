from fastapi import APIRouter
from app.core.logger import logger

router = APIRouter()

@router.get("/health", response_model=dict)
async def health_check():
    """
    Check if the API is running and responsive.
    """
    logger.info("Health check endpoint pinged.")
    return {
        "status": "ok",
        "message": "Industrial OCR Platform API is running."
    }
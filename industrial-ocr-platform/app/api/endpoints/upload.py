from fastapi import APIRouter, UploadFile, File, HTTPException
from app.core.storage import save_upload_file
from app.core.logger import logger
import os

router = APIRouter()

# Whitelist of allowed file types for our OCR pipeline
ALLOWED_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg", ".tiff"}

@router.post("/")
async def upload_document(file: UploadFile = File(...)):
    """
    Upload an industrial document (PDF or Image) for future processing.
    """
    logger.info(f"Received upload request for file: {file.filename}")

    # 1. Validate File Extension
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        logger.warning(f"Rejected upload with invalid extension: {ext}")
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file type. Allowed types are: {', '.join(ALLOWED_EXTENSIONS)}"
        )

    # 2. Save the file securely
    try:
        saved_file_info = await save_upload_file(file)
        
        # In a later phase, this is exactly where we will trigger Celery:
        # task = process_document_task.delay(saved_file_info["saved_path"])
        
        return {
            "status": "success",
            "message": "File uploaded and stored successfully.",
            "data": saved_file_info
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail="Could not save the uploaded file.")
import os
import shutil
import uuid
from fastapi import UploadFile
from app.core.config import settings
from app.core.logger import logger

async def save_upload_file(upload_file: UploadFile) -> dict:
    """
    Saves an uploaded file to the configured UPLOAD_DIR with a unique UUID filename.
    Returns a dictionary containing the original filename, unique ID, and the saved absolute path.
    """
    try:
        # Extract the extension (e.g., '.pdf', '.png')
        file_extension = os.path.splitext(upload_file.filename)[1].lower()
        
        # Generate a unique ID for this document
        document_id = uuid.uuid4().hex
        unique_filename = f"{document_id}{file_extension}"
        
        # Construct the full save path
        file_path = os.path.join(settings.UPLOAD_DIR, unique_filename)

        # Write the file to disk
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(upload_file.file, buffer)

        logger.info(f"Successfully saved uploaded file to {file_path}")
        
        return {
            "document_id": document_id,
            "original_filename": upload_file.filename,
            "saved_path": file_path
        }
        
    except Exception as e:
        logger.error(f"Error saving file {upload_file.filename}: {str(e)}")
        raise e
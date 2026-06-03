import os
import uuid
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from app.db.database import engine, Base
from app.workers.tasks import process_document_task
from celery.result import AsyncResult
from app.workers.celery_app import celery_app
from app.db.session import connect_to_mongo, close_mongo_connection
from app.api import api_router

app = FastAPI(title="Industrial OCR API - Async Edition", version="2.0.0")

# Enable CORS for frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Connect to MongoDB on Startup, disconnect on Shutdown
@app.on_event("startup")
async def startup_db_client():
    await connect_to_mongo()

@app.on_event("shutdown")
async def shutdown_db_client():
    await close_mongo_connection()

# Ensure database and upload directories exist
Base.metadata.create_all(bind=engine)
UPLOAD_DIR = "./storage/uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

# Create and mount static directory for frontend
STATIC_DIR = "./static"
os.makedirs(STATIC_DIR, exist_ok=True)
app.mount("/static", StaticFiles(directory="static"), name="static")
app.mount("/assets", StaticFiles(directory="static/assets"), name="assets")

# Mount API router
app.include_router(api_router, prefix="/api/v1")

@app.get("/")
def serve_dashboard():
    """Serves the frontend HTML dashboard."""
    return FileResponse(os.path.join(STATIC_DIR, "index.html"))

@app.get("/favicon.svg")
def serve_favicon():
    """Serves the favicon."""
    return FileResponse(os.path.join(STATIC_DIR, "favicon.svg"))

@app.get("/icons.svg")
def serve_icons():
    """Serves the UI icons file."""
    return FileResponse(os.path.join(STATIC_DIR, "icons.svg"))

@app.post("/api/v1/extract")
async def extract_document_async(file: UploadFile = File(...)):
    """Accepts a file, saves it, and triggers a background Celery task."""
    if not (file.content_type.startswith("image/") or file.content_type == "application/pdf"):
        raise HTTPException(status_code=400, detail="Must be an image or PDF.")

    # 1. Save the file temporarily to disk
    file_id = str(uuid.uuid4())
    ext = ".pdf" if file.content_type == "application/pdf" else ".jpg"
    temp_file_path = os.path.join(UPLOAD_DIR, f"{file_id}{ext}")
    
    with open(temp_file_path, "wb") as f:
        f.write(await file.read())

    # 2. Send the job to the Celery Worker queue
    task = process_document_task.delay(temp_file_path, file.filename)

    # 3. Respond instantly! (Takes < 0.1 seconds)
    return JSONResponse(status_code=202, content={
        "message": "Document accepted for processing.",
        "task_id": task.id,
        "status_url": f"/api/v1/status/{task.id}"
    })

@app.get("/api/v1/status/{task_id}")
def get_task_status(task_id: str):
    """Check if the background OCR job is finished."""
    task_result = AsyncResult(task_id, app=celery_app)
    
    if task_result.state == 'PENDING':
        return {"task_id": task_id, "status": "Processing..."}
    elif task_result.state == 'SUCCESS':
        return {"task_id": task_id, "status": "Completed", "result": task_result.result}
    else:
        return {"task_id": task_id, "status": "Failed", "error": str(task_result.info)}
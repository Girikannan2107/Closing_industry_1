from fastapi import APIRouter, HTTPException
from celery.result import AsyncResult
from app.workers.tasks import process_document_task
from app.workers.celery_app import celery_app

router = APIRouter()

@router.post("/process-dummy")
async def trigger_dummy_processing(document_name: str = "test_document.pdf"):
    """
    Triggers a simulated background OCR task.
    """
    # .delay() is how we tell Celery to push this to Redis instead of running it immediately
    task = process_document_task.delay(document_name)
    
    return {
        "message": "Task successfully submitted to the background worker.",
        "task_id": task.id,
        "status_url": f"/api/v1/tasks/status/{task.id}"
    }

@router.get("/status/{task_id}")
async def get_task_status(task_id: str):
    """
    Check the current status and progress of a background task.
    """
    task_result = AsyncResult(task_id, app=celery_app)
    
    response = {
        "task_id": task_id,
        "status": task_result.status,
    }
    
    # If the task is finished, return the result
    if task_result.ready():
        response["result"] = task_result.result
    # If the task is in progress, return the custom progress metadata we set
    elif task_result.status == "PROGRESS":
        response["meta"] = task_result.info
        
    return response
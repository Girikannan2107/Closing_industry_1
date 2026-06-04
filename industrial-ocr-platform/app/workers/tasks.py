# app/workers/tasks.py
import fitz
import base64
import requests
import json
import os
import shutil
import uuid
import time
from datetime import datetime
from app.workers.celery_app import celery_app
from app.core.logger import logger
from app.db.db_mongo import get_sync_mongo_db
from app.core.config import settings

@celery_app.task(bind=True, name="process_document_task")
def process_document_task(self, file_path: str, filename: str, doc_id: str = None):
    """Background task that uses Local Ollama VLM to extract ALL document data."""
    logger.info(f"Worker picked up VLM task for file: {filename}, task_id: {self.request.id}")
    
    if not doc_id:
        doc_id = str(uuid.uuid4())
        
    db_mongo = get_sync_mongo_db()
    
    # 1. Set Initial Status in MongoDB (So frontend progress bars work)
    db_mongo.documents.update_one(
        {"id": doc_id},
        {"$set": {
            "status": "processing",
            "progress": 10,
            "filename": filename,
            "upload_time": datetime.utcnow().isoformat()
        }},
        upsert=True
    )
    
    try:
        # 2. Convert PDF to Base64 Images
        logger.info(f"Converting {filename} to images for VLM processing...")
        db_mongo.documents.update_one({"id": doc_id}, {"$set": {"progress": 30}})
        
        pdf_document = fitz.open(file_path)
        pages_count = len(pdf_document)
        base64_images = []
        
        for page_num in range(pages_count):
            page = pdf_document.load_page(page_num)
            # CHANGE DPI TO 96 (Speeds up CPU inference drastically)
            pix = page.get_pixmap(dpi=96) 
            img_data = pix.tobytes("png")
            base64_images.append(base64.b64encode(img_data).decode('utf-8'))
            
        # ---> YOU MISSED THIS LINE! ADD IT RIGHT HERE <---
        pdf_document.close()

        # 3. Construct the Master Prompt for LLaVA
        logger.info(f"Sending {pages_count} pages to Local Ollama ({settings.OLLAMA_MODEL})...")
        db_mongo.documents.update_one({"id": doc_id}, {"$set": {"progress": 50, "status": "ocr_running"}})
        
        prompt = """
        You are an elite industrial document extraction AI. Analyze these foundry production plans and batch sheets.
        Extract ALL data into a STRICT JSON format. Do not use random or mock data. Read the actual text.
        
        Ensure the JSON matches this exact structure:
        {
          "document_summary": {
            "batch_no": "Extracted batch or heat number",
            "customer": "Extracted customer name",
            "total_liquid_weight": "Number",
            "handwritten_notes": "Extract any handwritten remarks, especially regarding Ladle pouring or tapping"
          },
          "heat_records": [
            {
              "heat_no": "e.g., A09580-01",
              "product_details": {
                "description": "",
                "grade": "",
                "casting_weight": 0.0,
                "liquid_weight": 0.0,
                "qty": 0.0
              },
              "qa_parameters": {
                "hardness_range_mould": "",
                "core_oven_baking_on_time": ""
              },
              "pouring_details": {
                "date": "",
                "pouring_temp": "",
                "tapping_temp": ""
              },
              "materials_consumed": [
                 { "code": "", "name": "", "qty": 0.0 }
              ]
            }
          ],
          "final_material_summary_table": [
             { "p_order": "", "material_code": "", "description": "", "qty": 0.0 }
          ]
        }
        
        OUTPUT ONLY VALID JSON. No markdown blocks, no explanations.
        """

       # 4. Call Local Ollama Model API
# Call Local Ollama Model API
        payload = {
            "model": settings.OLLAMA_MODEL,
            "prompt": prompt,
            "images": base64_images,
            "stream": False,
            "format": "json", 
            "options": {
                "num_ctx": 8192,      
                "num_predict": 4096   
            }
        }
        
        # CHANGE TIMEOUT TO 1800 (30 minutes)
        response = requests.post(settings.OLLAMA_URL, json=payload, timeout=1800)
        response.raise_for_status()
        
        db_mongo.documents.update_one({"id": doc_id}, {"$set": {"progress": 90, "status": "validation"}})
        
        # 5. Parse the AI Response safely
        result_text = response.json().get("response", "{}")
        
        # Failsafe: Strip markdown blocks if Ollama accidentally leaked them
        result_text = result_text.strip()
        if result_text.startswith("```json"):
            result_text = result_text[7:]
        if result_text.endswith("```"):
            result_text = result_text[:-3]
            
        try:
            ai_data = json.loads(result_text.strip())
        except json.JSONDecodeError as json_err:
            logger.error(f"Raw cut-off output: {result_text}")
            raise Exception(f"AI generated invalid JSON (likely too long or bad character): {str(json_err)}")
        
        # 6. Copy file to static folder for frontend viewing
        static_upload_dir = "./static/uploads"
        os.makedirs(static_upload_dir, exist_ok=True)
        persistent_filename = f"{doc_id}_{filename}"
        persistent_file_path = os.path.join(static_upload_dir, persistent_filename)
        shutil.copy(file_path, persistent_file_path)

        if os.path.exists(file_path):
            os.remove(file_path)
            
        # 7. Save Final Structured Data to MongoDB
        final_record = {
            "status": "completed",
            "progress": 100,
            "filepath": f"/static/uploads/{persistent_filename}",
            "pages": pages_count,
            "structured_data": ai_data # This contains the massive, REAL nested JSON
        }
        
        db_mongo.documents.update_one(
            {"id": doc_id},
            {"$set": final_record}
        )

        logger.info(f"Successfully processed and saved real VLM data for {doc_id}!")
        return {"status": "completed", "doc_id": doc_id}

    except Exception as e:
        logger.error(f"Ollama Worker failed: {str(e)}")
        db_mongo.documents.update_one(
            {"id": doc_id},
            {"$set": {
                "status": "failed",
                "progress": 100,
                "error": str(e)
            }}
        )
        return {"status": "failed", "error": str(e)}
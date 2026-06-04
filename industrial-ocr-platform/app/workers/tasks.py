# app/workers/tasks.py
import fitz
import base64
import requests
import json
import os
import shutil
import uuid
from datetime import datetime
from app.workers.celery_app import celery_app
from app.core.logger import logger
from app.db.db_mongo import get_sync_mongo_db
from app.core.config import settings

@celery_app.task(bind=True, name="process_document_task")
def process_document_task(self, file_path: str, filename: str, doc_id: str = None):
    """Background task that uses Llama 3.2 Vision with Page-by-Page extraction."""
    logger.info(f"Worker picked up Llama 3.2 VLM task for file: {filename}, task_id: {self.request.id}")
    
    if not doc_id:
        doc_id = str(uuid.uuid4())
        
    db_mongo = get_sync_mongo_db()
    
    # 1. Set Initial Status
    db_mongo.documents.update_one(
        {"id": doc_id},
        {"$set": {
            "status": "processing",
            "progress": 5,
            "filename": filename,
            "upload_time": datetime.utcnow().isoformat()
        }},
        upsert=True
    )
    
    try:
        # 2. Convert PDF to Base64 Images (96 DPI for speed)
        logger.info(f"Converting {filename} to images...")
        pdf_document = fitz.open(file_path)
        pages_count = len(pdf_document)
        base64_images = []
        
        for page_num in range(pages_count):
            page = pdf_document.load_page(page_num)
            # Bump DPI to 150 for clearer text reading
            pix = page.get_pixmap(dpi=150) 
            img_data = pix.tobytes("png")
            base64_images.append(base64.b64encode(img_data).decode('utf-8'))
        # CRITICAL FIX: Close the PDF so Windows can delete it later (Fixes WinError 32)
        pdf_document.close()

        # 3. Master Aggregation Dictionary
        final_aggregated_data = {
            "document_summary": {},
            "heat_records": [],
            "final_material_summary_table": []
        }

        # 4. PAGE-BY-PAGE EXTRACTION LOOP
        for index, page_b64 in enumerate(base64_images):
            current_page = index + 1
            logger.info(f"Sending Page {current_page}/{pages_count} to Llama 3.2 Vision...")
            
            # Update progress bar dynamically based on the page
            current_progress = 10 + int((current_page / pages_count) * 75)
            db_mongo.documents.update_one(
                {"id": doc_id}, 
                {"$set": {"progress": current_progress, "status": f"processing_page_{current_page}"}}
            )
            
            prompt = """
            You are a strict data digitization engine. You must perform EXACT TEXT EXTRACTION from this single page of a foundry document.
            
            CRITICAL RULES:
            1. Transcribe the text EXACTLY as it appears character-by-character. Do not summarize or guess.
            2. NEVER write "Na", "N/A", "NaN", or "null". 
            3. If a field, table cell, or value is missing or blank on the page, you MUST leave it as a completely empty string "".
            4. Ensure exact numeric precision for all weights, temperatures, and quantities.

            Expected JSON structure for whatever you find on this page:
            {
              "document_summary": {
                "batch_no": "",
                "customer": "",
                "total_liquid_weight": 0.0,
                "handwritten_notes": ""
              },
              "heat_records": [
                {
                  "heat_no": "",
                  "product_details": { "description": "", "grade": "", "casting_weight": 0.0, "liquid_weight": 0.0, "qty": 0.0 },
                  "qa_parameters": { "hardness_range_mould": "", "core_oven_baking_on_time": "" },
                  "pouring_details": { "date": "", "pouring_temp": "", "tapping_temp": "" },
                  "materials_consumed": [ { "code": "", "name": "", "qty": 0.0 } ]
                }
              ],
              "final_material_summary_table": [
                 { "p_order": "", "material_code": "", "description": "", "qty": 0.0 }
              ]
            }
            
            OUTPUT ONLY VALID JSON. No markdown blocks, no explanations.
            """

            payload = {
                "model": "llava",
                "prompt": prompt,
                "images": [page_b64], # ONLY ONE IMAGE
                "stream": False,
                "format": "json",
                "options": {
                    "num_ctx": 4096,      # Plenty of memory for a single page
                    "num_predict": 2048   # Enough token output for a single page
                }
            }
            
            # 5-minute timeout per page is more than enough for Llama 3.2
            response = requests.post(settings.OLLAMA_URL, json=payload, timeout=300)
            response.raise_for_status()
            
            # Parse the AI Response safely
            result_text = response.json().get("response", "{}").strip()
            
            # Strip markdown if Llama 3.2 accidentally includes it
            if result_text.startswith("```json"): 
                result_text = result_text[7:]
            if result_text.startswith("```"): 
                result_text = result_text[3:]
            if result_text.endswith("```"): 
                result_text = result_text[:-3]
                
            try:
                page_data = json.loads(result_text.strip())
                
                # Aggregate the Data!
                if "document_summary" in page_data and isinstance(page_data["document_summary"], dict):
                    for k, v in page_data["document_summary"].items():
                        if v and not final_aggregated_data["document_summary"].get(k):
                            final_aggregated_data["document_summary"][k] = v
                            
                if "heat_records" in page_data and isinstance(page_data["heat_records"], list):
                    final_aggregated_data["heat_records"].extend(page_data["heat_records"])
                    
                if "final_material_summary_table" in page_data and isinstance(page_data["final_material_summary_table"], list):
                    final_aggregated_data["final_material_summary_table"].extend(page_data["final_material_summary_table"])

            except json.JSONDecodeError as json_err:
                logger.warning(f"Failed to parse JSON on page {current_page}. Skipping. Error: {str(json_err)}")
                continue

        # 5. Finalize the Database Record
        db_mongo.documents.update_one({"id": doc_id}, {"$set": {"progress": 95, "status": "finalizing"}})
        
        # Copy file to static folder for frontend viewing
        static_upload_dir = "./static/uploads"
        os.makedirs(static_upload_dir, exist_ok=True)
        persistent_filename = f"{doc_id}_{filename}"
        persistent_file_path = os.path.join(static_upload_dir, persistent_filename)
        shutil.copy(file_path, persistent_file_path)

        # Safely remove the temp file now that PyMuPDF is closed
        if os.path.exists(file_path):
            os.remove(file_path)
            
        # Save Final Structured Data to MongoDB
        final_record = {
            "status": "completed",
            "progress": 100,
            "filepath": f"/static/uploads/{persistent_filename}",
            "pages": pages_count,
            "structured_data": final_aggregated_data
        }
        
        db_mongo.documents.update_one({"id": doc_id}, {"$set": final_record})

        logger.info(f"Successfully processed ALL {pages_count} pages for {doc_id}!")
        return {"status": "completed", "doc_id": doc_id}

    except Exception as e:
        logger.error(f"Llama 3.2 Worker failed: {str(e)}")
        db_mongo.documents.update_one(
            {"id": doc_id},
            {"$set": {
                "status": "failed",
                "progress": 100,
                "error": str(e)
            }}
        )
        return {"status": "failed", "error": str(e)}
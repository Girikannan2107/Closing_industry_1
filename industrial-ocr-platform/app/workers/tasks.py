# app/workers/tasks.py
import fitz
import numpy as np
import cv2
import time
import os
import shutil
import uuid
from datetime import datetime
from app.workers.celery_app import celery_app
from app.core.logger import logger
from app.db.db_mongo import get_sync_mongo_db
from app.core.config import settings

# Dependency Injection imports
from app.ocr.pipeline.s02_preproc import ImagePreprocessor
from app.ocr.engines.paddle_engine import PaddleEngine
from app.ocr.engines.layout_engine import LayoutEngine
from app.ocr.engines.llm_engine import OllamaLLMEngine
from app.services.mapping_service import MappingService
from app.ocr.engines.validator_engine import PydanticValidationEngine

# Instantiate concrete engine implementations (Dependency Injection)
ocr_engine = PaddleEngine()
layout_engine = LayoutEngine()
llm_engine = OllamaLLMEngine()
mapping_service = MappingService()
validation_engine = PydanticValidationEngine()
preprocessor = ImagePreprocessor()

@celery_app.task(bind=True, name="process_document_task")
def process_document_task(self, file_path: str, filename: str, doc_id: str = None):
    """
    Background worker orchestrating the Hybrid OCR + LLM pipeline.
    """
    logger.info(f"Worker picked up Hybrid OCR + LLM task for file: {filename}, task_id: {self.request.id}")
    start_task_time = time.time()
    
    if not doc_id:
        doc_id = str(uuid.uuid4())
        
    db_mongo = get_sync_mongo_db()
    
    # 1. Initialize Document Status in MongoDB
    db_mongo.documents.update_one(
        {"id": doc_id},
        {"$set": {
            "status": "processing",
            "progress": 5,
            "filename": filename,
            "upload_time": datetime.utcnow().isoformat(),
            "stages_telemetry.Upload": {"status": "Completed", "confidence": 1.0, "time_ms": 100}
        }},
        upsert=True
    )
    
    try:
        # 2. Ingest Document and Extract Page Images
        is_pdf = file_path.lower().endswith('.pdf')
        pages_images = []
        
        t0 = time.time()
        if is_pdf:
            pdf_document = fitz.open(file_path)
            pages_count = len(pdf_document)
            for page_num in range(pages_count):
                page = pdf_document.load_page(page_num)
                # 300 DPI for high precision
                pix = page.get_pixmap(matrix=fitz.Matrix(300 / 72.0, 300 / 72.0))
                img_array = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.h, pix.w, pix.n)
                
                if pix.n == 4:
                    img_array = cv2.cvtColor(img_array, cv2.COLOR_RGBA2BGR)
                elif pix.n == 3:
                    img_array = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)
                elif pix.n == 1:
                    img_array = cv2.cvtColor(img_array, cv2.COLOR_GRAY2BGR)
                
                pages_images.append(img_array)
            pdf_document.close()
        else:
            # Single image ingestion
            pages_count = 1
            img = cv2.imread(file_path)
            if img is None:
                raise Exception(f"Failed to read image at path: {file_path}")
            pages_images.append(img)
            
        ingest_time_ms = int((time.time() - t0) * 1000)
        logger.info(f"Ingested {pages_count} pages in {ingest_time_ms}ms.")

        # 3. Set Up Aggregation Structures
        aggregated_raw_data = {
            "product_details": {},
            "qa_parameters": {},
            "inspection_parameters": {},
            "pouring_details": {},
            "material_consumption": {},
            "table_data": []
        }
        
        raw_ocr_pages = []
        raw_llm_pages = []
        validation_reports = []
        confidence_scores = []
        
        total_prep_time = 0.0
        total_ocr_time = 0.0
        total_layout_time = 0.0
        total_llm_time = 0.0
        total_val_time = 0.0

        # 4. Page-by-Page Hybrid Execution Loop
        for index, img_raw in enumerate(pages_images):
            current_page = index + 1
            logger.info(f"Executing Hybrid Pipeline on Page {current_page}/{pages_count}...")
            
            # Update status / progress
            current_progress = 10 + int((current_page / pages_count) * 75)
            db_mongo.documents.update_one(
                {"id": doc_id}, 
                {"$set": {
                    "progress": current_progress, 
                    "status": f"processing_page_{current_page}",
                    "stages_telemetry.Preprocessing.status": "Running",
                    "stages_telemetry.OCR.status": "Running"
                }}
            )
            
            # Step A: Image Preprocessing
            t_prep = time.time()
            processed_img = preprocessor.process(img_raw)
            total_prep_time += (time.time() - t_prep)
            
            # Step B: OCR Engine (PaddleOCR)
            t_ocr = time.time()
            ocr_results = ocr_engine.extract_text_from_image(processed_img)
            total_ocr_time += (time.time() - t_ocr)
            
            # Calculate page-level OCR confidence score
            if ocr_results:
                page_conf = sum(item["confidence"] for item in ocr_results) / len(ocr_results)
            else:
                page_conf = 0.0
            confidence_scores.append(page_conf)
            raw_ocr_pages.append(ocr_results)
            
            # Step C: Layout Segmentation Engine
            t_lay = time.time()
            layout_data = layout_engine.detect_layout(processed_img, ocr_results)
            total_layout_time += (time.time() - t_lay)
            
            # Step D: Mapping Service & prompt building
            structured_context = mapping_service.generate_structured_context(layout_data, current_page)
            prompt_template = mapping_service.get_prompt_template()
            
            # Step E: Ollama LLM Mapping Engine (Llama 3.1)
            t_llm = time.time()
            llm_json = llm_engine.map_to_schema(structured_context, prompt_template)
            total_llm_time += (time.time() - t_llm)
            raw_llm_pages.append(llm_json)
            
            # Step F: Pydantic Validation & Fallback Cleaning
            t_val = time.time()
            validated_json, report = validation_engine.validate(llm_json)
            total_val_time += (time.time() - t_val)
            validation_reports.append(report)
            
            # Merge fields into aggregated dictionaries (First non-empty value wins)
            for section in ["product_details", "qa_parameters", "inspection_parameters", "pouring_details", "material_consumption"]:
                sec_data = validated_json.get(section, {})
                if isinstance(sec_data, dict):
                    for k, v in sec_data.items():
                        if v and not aggregated_raw_data[section].get(k):
                            aggregated_raw_data[section][k] = v
            
            # Merge table logs
            table_rows = validated_json.get("table_data", [])
            if isinstance(table_rows, list):
                aggregated_raw_data["table_data"].extend(table_rows)

        # 5. Calculate Metrics & Benchmarks
        overall_confidence = float(np.mean(confidence_scores)) if confidence_scores else 0.0
        overall_validation_score = int(np.mean([rep["validation_score"] for rep in validation_reports])) if validation_reports else 0
        overall_accuracy_rate = round(overall_confidence * 100.0, 1)

        # 6. Copy file to static folder for web viewing
        static_upload_dir = "./static/uploads"
        os.makedirs(static_upload_dir, exist_ok=True)
        persistent_filename = f"{doc_id}_{filename}"
        persistent_file_path = os.path.join(static_upload_dir, persistent_filename)
        shutil.copy(file_path, persistent_file_path)

        # Remove temp upload file safely
        if os.path.exists(file_path):
            os.remove(file_path)

        # 7. Save complete data record back to MongoDB
        final_record = {
            "status": "completed",
            "progress": 100,
            "filepath": f"/static/uploads/{persistent_filename}",
            "pages": pages_count,
            "confidence_score": overall_confidence,
            "accuracy_rate": overall_accuracy_rate,
            "validation_score": overall_validation_score,
            "structured_data": {
                "product_details": aggregated_raw_data["product_details"],
                "qa_parameters": aggregated_raw_data["qa_parameters"],
                "inspection_parameters": aggregated_raw_data["inspection_parameters"],
                "pouring_details": aggregated_raw_data["pouring_details"],
                "material_consumption": aggregated_raw_data["material_consumption"]
            },
            "table_data": aggregated_raw_data["table_data"],
            "raw_ocr": raw_ocr_pages,
            "llm_output": raw_llm_pages,
            "validation_report": validation_reports,
            "stages_telemetry": {
                "Upload": {"status": "Completed", "confidence": 1.0, "time_ms": 100},
                "Preprocessing": {"status": "Completed", "confidence": 1.0, "time_ms": int(total_prep_time * 1000)},
                "Table Detection": {"status": "Completed", "confidence": 1.0, "time_ms": int(total_layout_time * 1000)},
                "OCR": {"status": "Completed", "confidence": overall_confidence, "time_ms": int(total_ocr_time * 1000)},
                "Key-Value Extraction": {"status": "Completed", "confidence": 1.0, "time_ms": int(total_llm_time * 1000)},
                "Validation Engine": {"status": "Completed", "confidence": 1.0, "time_ms": int(total_val_time * 1000)},
                "Database Storage": {"status": "Completed", "confidence": 1.0, "time_ms": 50}
            },
            "timeline": [
                {"status": "Uploaded", "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")},
                {"status": "Processed", "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")},
                {"status": "Validated", "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
            ]
        }
        
        db_mongo.documents.update_one({"id": doc_id}, {"$set": final_record})
        
        total_task_time = int((time.time() - start_task_time) * 1000)
        logger.info(f"Task completed successfully in {total_task_time}ms. Saved doc_id: {doc_id} to MongoDB.")
        return {"status": "completed", "doc_id": doc_id}
        
    except Exception as e:
        logger.error(f"Hybrid OCR Pipeline worker failed: {str(e)}")
        db_mongo.documents.update_one(
            {"id": doc_id},
            {"$set": {
                "status": "failed",
                "progress": 100,
                "error": str(e)
            }}
        )
        return {"status": "failed", "error": str(e)}
# test_hybrid_pipeline.py
import os
import sys
import json

# Ensure project root is in python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.workers.tasks import process_document_task
from app.db.db_mongo import get_sync_mongo_db
from app.core.logger import logger

def test_pipeline():
    # Pick one of the uploaded PDFs
    test_pdf_path = "./storage/uploads/25162d00fa844c019c55ce8ed13c092a.pdf"
    
    if not os.path.exists(test_pdf_path):
        # Check alternative
        test_pdf_path = "./storage/uploads/6a6a5ee0673140d08cf72fe0f30642a6.pdf"
        
    if not os.path.exists(test_pdf_path):
        logger.error("No test PDF found. Please upload one first or ensure it exists under ./storage/uploads/")
        return False
        
    logger.info(f"Running hybrid pipeline test on file: {test_pdf_path}")
    doc_id = "test-verification-id-1234"
    
    # Run the worker task synchronously
    result = process_document_task(test_pdf_path, "test_file.pdf", doc_id)
    
    logger.info(f"Task result: {result}")
    
    # Query MongoDB to verify record insertion and structure
    db = get_sync_mongo_db()
    doc = db.documents.find_one({"id": doc_id})
    
    if not doc:
        logger.error("Failed to find processed document in MongoDB!")
        return False
        
    logger.info("Successfully fetched processed document from MongoDB.")
    
    # Validate structure
    structured = doc.get("structured_data", {})
    table_data = doc.get("table_data", [])
    
    logger.info("--- Extracted Product Details ---")
    logger.info(json.dumps(structured.get("product_details"), indent=2))
    
    logger.info("--- Extracted QA Parameters ---")
    logger.info(json.dumps(structured.get("qa_parameters"), indent=2))
    
    logger.info(f"Extracted Table Rows count: {len(table_data)}")
    if table_data:
        logger.info("First row sample:")
        logger.info(json.dumps(table_data[0], indent=2))
        
    # Assertions
    assert "product_details" in structured, "product_details missing"
    assert "qa_parameters" in structured, "qa_parameters missing"
    assert "inspection_parameters" in structured, "inspection_parameters missing"
    assert "pouring_details" in structured, "pouring_details missing"
    assert "material_consumption" in structured, "material_consumption missing"
    
    # Check for invalid values
    for section_name, section in structured.items():
        if isinstance(section, dict):
            for k, v in section.items():
                assert v not in ["Na", "N/A", "NaN", "null"], f"Found invalid value '{v}' in field '{k}' of section '{section_name}'"
                
    for row in table_data:
        for k, v in row.items():
            assert v not in ["Na", "N/A", "NaN", "null"], f"Found invalid value '{v}' in table cell '{k}'"
            
    logger.info("All pipeline schema assertions passed successfully! No 'N/A' or 'null' values found.")
    return True

if __name__ == "__main__":
    try:
        success = test_pipeline()
        sys.exit(0 if success else 1)
    except Exception as e:
        logger.exception(f"Pipeline test failed: {e}")
        sys.exit(1)

from sqlalchemy import Column, Integer, String, DateTime, JSON
from sqlalchemy.sql import func
from app.db.database import Base

class DocumentExtraction(Base):
    """SQLAlchemy Model for the entire multi-page VLM Document Extraction."""
    __tablename__ = "document_extractions"

    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(String, unique=True, index=True)
    filename = Column(String)
    status = Column(String, default="uploaded") # uploaded, processing, completed, failed
    upload_time = Column(DateTime(timezone=True), server_default=func.now())
    
    # Store the complex nested dicts extracted by Ollama directly as JSON
    summary = Column(JSON, nullable=True)
    heat_records = Column(JSON, nullable=True)
    final_material_summary_table = Column(JSON, nullable=True)
    error_message = Column(String, nullable=True)
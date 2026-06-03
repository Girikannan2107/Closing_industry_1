from sqlalchemy import Column, Integer, String, Float, DateTime
from sqlalchemy.sql import func
from app.db.database import Base

class PouringRecord(Base):
    """The SQL Table representing our extracted Product Details."""
    __tablename__ = "pouring_records"

    id = Column(Integer, primary_key=True, index=True)
    
    # We map these exactly to the output of our Phase 12 Schema Validator
    heat_no = Column(String, index=True)
    customer = Column(String)
    grade = Column(String)
    casting_weight = Column(Float)
    liquid_weight = Column(Float)
    qty = Column(Float)
    
    # Automatically record when the OCR engine saved this file
    created_at = Column(DateTime(timezone=True), server_default=func.now())
from sqlalchemy.orm import Session
from app.db.models import PouringRecord
from app.core.logger import logger

def create_pouring_record(db: Session, validated_data: dict):
    """Saves the perfectly cleaned OCR data into the SQL database."""
    try:
        db_record = PouringRecord(
            heat_no=validated_data.get("heat_no"),
            customer=validated_data.get("customer"),
            grade=validated_data.get("grade"),
            casting_weight=validated_data.get("casting_weight"),
            liquid_weight=validated_data.get("liquid_weight"),
            qty=validated_data.get("qty")
        )
        
        db.add(db_record)
        db.commit()
        db.refresh(db_record)
        
        logger.info(f"Successfully saved Record ID {db_record.id} to the database!")
        return db_record
        
    except Exception as e:
        logger.error(f"Database insertion failed: {str(e)}")
        db.rollback()
        return None
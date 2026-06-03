import numpy as np
from app.ocr.engines.paddle_engine import PaddleEngine
from app.core.logger import logger

class TextExtractor:
    """Pipeline Stage 3: Raw Text and Anchor Extraction."""
    
    def __init__(self):
        self.paddle_engine = PaddleEngine()

    def process(self, image: np.ndarray) -> list:
        """
        Passes the preprocessed image to the OCR engine and returns structured data.
        """
        try:
            return self.paddle_engine.extract_text(image)
        except Exception as e:
            logger.error(f"CRITICAL: Text extraction failed: {str(e)}")
            raise e


            
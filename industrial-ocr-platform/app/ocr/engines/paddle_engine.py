from paddleocr import PaddleOCR
from app.core.logger import logger
import numpy as np

class PaddleEngine:
    """Wrapper for the PaddleOCR Deep Learning model."""
    
    def __init__(self):
        logger.info("Initializing PaddleOCR Engine (Downloading weights if first run)...")
        # use_angle_cls=True enables the AI to digitally flip upside-down/sideways text
        # lang='en' is optimized for English characters and numbers
        self.ocr = PaddleOCR(use_angle_cls=True, lang='en', show_log=False)

    def extract_text(self, image: np.ndarray) -> list:
        """
        Extracts text, bounding box coordinates (anchors), and confidence scores.
        """
        logger.info("Running PaddleOCR inference...")
        
        # Run the AI
        results = self.ocr.ocr(image, cls=True)

        extracted_data = []
        
        # If the image is completely blank or processing fails
        if not results or not results[0]:
            logger.warning("No text detected in image.")
            return extracted_data

        # Parse the PaddleOCR output structure
        for line in results[0]:
            bbox = line[0]         # List of 4 points: [[x1,y1], [x2,y2], [x3,y3], [x4,y4]]
            text = line[1][0]      # The actual string recognized
            confidence = line[1][1] # Float representing certainty

            extracted_data.append({
                "text": text,
                "bbox": bbox,
                "confidence": float(confidence)
            })

        logger.info(f"Successfully extracted {len(extracted_data)} text blocks/anchors.")
        return extracted_data
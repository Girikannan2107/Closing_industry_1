from paddleocr import PaddleOCR
from app.ocr.engines.base import BaseOCREngine
from app.core.logger import logger
import numpy as np
import cv2
import fitz
from typing import List, Dict, Any

class PaddleEngine(BaseOCREngine):
    """Wrapper for the PaddleOCR Deep Learning model implementing BaseOCREngine."""
    
    def __init__(self):
        logger.info("Initializing PaddleOCR Engine (Downloading weights if first run)...")
        # use_angle_cls=True enables the AI to digitally flip upside-down/sideways text
        # lang='en' is optimized for English characters and numbers
        self.ocr = PaddleOCR(use_angle_cls=True, lang='en', show_log=False)

    def extract_text_from_image(self, image: np.ndarray) -> List[Dict[str, Any]]:
        """
        Extracts text, bounding box coordinates, and confidence scores from an image.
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
                "bbox": [[float(p[0]), float(p[1])] for p in bbox],
                "confidence": float(confidence)
            })

        logger.info(f"Successfully extracted {len(extracted_data)} text blocks/anchors.")
        return extracted_data

    def extract_text_from_pdf(self, pdf_path: str) -> List[List[Dict[str, Any]]]:
        """
        Converts PDF pages into images and runs OCR on each page.
        """
        logger.info(f"Converting PDF {pdf_path} to images for PaddleOCR...")
        pages_ocr = []
        try:
            doc = fitz.open(pdf_path)
            # Use 300 DPI for high-resolution text recognition
            matrix = fitz.Matrix(300 / 72.0, 300 / 72.0)
            
            for page_num in range(len(doc)):
                logger.info(f"Processing PDF page {page_num + 1}/{len(doc)}...")
                page = doc.load_page(page_num)
                pix = page.get_pixmap(matrix=matrix)
                
                # Convert Pixmap bytes to Numpy array
                img_array = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.h, pix.w, pix.n)
                
                # Convert color spaces for OpenCV
                if pix.n == 4:
                    img_array = cv2.cvtColor(img_array, cv2.COLOR_RGBA2BGR)
                elif pix.n == 3:
                    img_array = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)
                elif pix.n == 1:
                    img_array = cv2.cvtColor(img_array, cv2.COLOR_GRAY2BGR)
                
                # Run OCR on the page image
                page_ocr_results = self.extract_text_from_image(img_array)
                pages_ocr.append(page_ocr_results)
                
            doc.close()
            logger.info("PDF OCR processing completed successfully.")
            return pages_ocr
        except Exception as e:
            logger.error(f"CRITICAL: PDF OCR extraction failed: {str(e)}")
            raise e
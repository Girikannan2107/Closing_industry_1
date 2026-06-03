import fitz  # PyMuPDF
import numpy as np
import cv2
from app.core.logger import logger
from typing import List

class PDFProcessor:
    """Handles the extraction of pages from a PDF and conversion to high-res images."""
    
    def __init__(self, dpi: int = 300):
        self.dpi = dpi
        # Calculate the zoom matrix for 300 DPI (Standard PDF is 72 DPI)
        self.zoom = self.dpi / 72.0
        self.matrix = fitz.Matrix(self.zoom, self.zoom)

    def convert_pdf_to_images(self, pdf_path: str) -> List[np.ndarray]:
        """
        Opens a PDF file and converts each page into an OpenCV-compatible NumPy array (BGR format).
        """
        logger.info(f"Opening PDF for processing: {pdf_path}")
        images = []

        try:
            # Open the document
            doc = fitz.open(pdf_path)
            total_pages = len(doc)
            logger.info(f"PDF loaded successfully. Total pages: {total_pages}")
            
            for page_num in range(total_pages):
                page = doc.load_page(page_num)
                
                # Render page to an image (Pixmap) using our 300 DPI matrix
                pix = page.get_pixmap(matrix=self.matrix)
                
                # Convert the raw Pixmap bytes into a NumPy array
                img_array = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.h, pix.w, pix.n)
                
                # PyMuPDF outputs RGB or RGBA. OpenCV expects BGR. We must convert it.
                if pix.n == 4:  # RGBA to BGR
                    img_array = cv2.cvtColor(img_array, cv2.COLOR_RGBA2BGR)
                elif pix.n == 3:  # RGB to BGR
                    img_array = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)
                elif pix.n == 1:  # Grayscale to BGR
                    img_array = cv2.cvtColor(img_array, cv2.COLOR_GRAY2BGR)
                    
                images.append(img_array)
                logger.info(f"Converted page {page_num + 1}/{total_pages} to image (Shape/Resolution: {img_array.shape})")
                
            doc.close()
            return images
            
        except Exception as e:
            logger.error(f"CRITICAL: Failed to process PDF {pdf_path}: {str(e)}")
            raise e
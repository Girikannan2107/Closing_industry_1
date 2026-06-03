import cv2
import numpy as np
from app.core.logger import logger

class ImagePreprocessor:
    """Handles high-precision deskewing, upscaling, and contrast enhancement."""
    
    def __init__(self):
        # CLAHE for contrast normalization
        self.clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))

    def _force_landscape(self, image: np.ndarray) -> np.ndarray:
        """Ensures the document is always natively landscape (width > height)."""
        h, w = image.shape[:2]
        if h > w:
            logger.info(f"Portrait detected (h:{h} > w:{w}). Forcing to Landscape.")
            # Rotate 90 degrees counter-clockwise to lay it flat
            return cv2.rotate(image, cv2.ROTATE_90_COUNTERCLOCKWISE)
        return image

    def _high_precision_deskew(self, image: np.ndarray) -> np.ndarray:
        """
        Calculates sub-degree skew based ONLY on long horizontal table lines.
        """
        # Create a temporary binary image
        thresh = cv2.adaptiveThreshold(image, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 31, 15)
        
        # Isolate horizontal lines (Kernel width 100 ensures only long table lines are detected)
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (100, 1))
        horizontal_lines = cv2.morphologyEx(thresh, cv2.MORPH_OPEN, kernel)
        
        coords = np.column_stack(np.where(horizontal_lines > 0))
        
        # Fallback to all text if no lines are found
        if len(coords) == 0:
            coords = np.column_stack(np.where(thresh > 0))
            if len(coords) == 0:
                return image

        # Calculate angle
        angle = cv2.minAreaRect(coords)[-1]
        
        if angle < -45:
            angle = -(90 + angle)
        else:
            angle = -angle

        # Tighter tolerance: Deskew even if it is off by 0.1 degrees
        if abs(angle) < 0.1:
            return image

        logger.info(f"High-precision deskewing by {angle:.3f} degrees")
        (h, w) = image.shape[:2]
        center = (w // 2, h // 2)
        M = cv2.getRotationMatrix2D(center, angle, 1.0)
        
        # Apply rotation
        rotated = cv2.warpAffine(
            image, M, (w, h), 
            flags=cv2.INTER_CUBIC, 
            borderMode=cv2.BORDER_CONSTANT, 
            borderValue=(255, 255, 255)
        )
        return rotated

    def _enhance_text_preserve_lines(self, image: np.ndarray) -> np.ndarray:
        """Upscales for small text and enhances contrast without bloating table borders."""
        logger.info("Upscaling image (1.5x) for small text and enhancing contrast...")
        
        # 1. Bicubic Upscale (Boosts DPI to ~450)
        upscaled = cv2.resize(image, (0, 0), fx=1.5, fy=1.5, interpolation=cv2.INTER_CUBIC)
        
        # 2. Denoise paper artifacts
        denoised = cv2.fastNlMeansDenoising(upscaled, h=10)
        
        # 3. Boost Contrast
        contrast = self.clahe.apply(denoised)
        
        # 4. Adaptive Threshold (Keeps lines thin, makes text sharp)
        binary = cv2.adaptiveThreshold(
            contrast, 255, 
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
            cv2.THRESH_BINARY, 
            31, 15
        )
        
        return binary

    def process(self, image: np.ndarray) -> np.ndarray:
        """The complete high-resolution OpenCV cleaning pipeline."""
        try:
            # 1. Grayscale
            if len(image.shape) == 3:
                gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            else:
                gray = image

            # 2. Force Landscape Output
            oriented = self._force_landscape(gray)

            # 3. High-Precision Deskew (Fixes < 1° tilts)
            deskewed = self._high_precision_deskew(oriented)

            # 4. Upscale & Enhance (Fixes small text and thick lines)
            final_image = self._enhance_text_preserve_lines(deskewed)

            return final_image
            
        except Exception as e:
            logger.error(f"Failed during image preprocessing: {str(e)}")
            return image
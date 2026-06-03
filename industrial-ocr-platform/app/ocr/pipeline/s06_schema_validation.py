from pydantic import BaseModel, Field
from typing import Optional
from thefuzz import fuzz
from app.core.logger import logger

class ProductDetails(BaseModel):
    heat_no: Optional[str] = Field(default=None)
    customer: Optional[str] = Field(default=None)
    grade: Optional[str] = Field(default=None)
    casting_weight: Optional[float] = Field(default=None)
    liquid_weight: Optional[float] = Field(default=None)
    qty: Optional[float] = Field(default=None)

class SchemaValidator:
    """Pipeline Stage 6: Geometric Anchor-Based Schema Validation."""
    
    def __init__(self):
        self.label_map = {
            "heat_no": ["Heat no", "Heat Number"],
            "customer": ["Customer"], 
            "grade": ["Grade", "CGirade"],
            "casting_weight": ["Casting Weight"],
            "liquid_weight": ["Liquid Weight"],
            "qty": ["Qty", "Qy"] # Added 'Qy' to catch the PaddleOCR typo
        }

    def _get_center(self, bbox: list) -> tuple:
        """Calculates the exact (X, Y) center of a text bounding box."""
        x_center = sum([p[0] for p in bbox]) / 4.0
        y_center = sum([p[1] for p in bbox]) / 4.0
        return x_center, y_center

    def _find_value_for_label(self, ocr_results: list, target_labels: list, threshold: int = 80) -> str:
        anchor = None
        
        # 1. Find the Anchor Label in the document
        for item in ocr_results:
            text_lower = item["text"].lower()
            for label in target_labels:
                label_lower = label.lower()
                
                # Case A: OCR merged the label and value into one string (e.g. "Heat no: A09580")
                if label_lower in text_lower:
                    start_idx = text_lower.find(label_lower) + len(label_lower)
                    remainder = item["text"][start_idx:].strip(" :;-")
                    if len(remainder) > 1:
                        return remainder
                        
                # Case B: We found the exact label by itself
                if fuzz.ratio(text_lower, label_lower) > threshold:
                    anchor = item
                    break
            if anchor:
                break
                
        if not anchor:
            return None
            
        # 2. Geometric Search: Find the closest text block to the RIGHT of the anchor
        ax, ay = self._get_center(anchor["bbox"])
        
        best_match = None
        min_dist = float('inf')
        
        for item in ocr_results:
            if item == anchor:
                continue
                
            ix, iy = self._get_center(item["bbox"])
            
            # Rule: The value must be to the right (ix > ax) 
            # AND it must be on roughly the same horizontal line (within 40 pixels Y-variance)
            if ix > ax and abs(iy - ay) < 40:
                dist = ix - ax
                if dist < min_dist:
                    min_dist = dist
                    best_match = item
                    
        if best_match:
            return best_match["text"].strip(" :;-")
            
        return None

    def _clean_float(self, text: str) -> float:
        if not text: return None
        try:
            clean_text = ''.join(c for c in text if c.isdigit() or c == '.')
            if not clean_text: return None
            return float(clean_text)
        except ValueError:
            return None

    def process(self, ocr_results: list) -> dict:
        logger.info("Running Geometric Schema Validation...")
        extracted = {}
        
        extracted["heat_no"] = self._find_value_for_label(ocr_results, self.label_map["heat_no"])
        extracted["customer"] = self._find_value_for_label(ocr_results, self.label_map["customer"])
        extracted["grade"] = self._find_value_for_label(ocr_results, self.label_map["grade"])
        
        extracted["casting_weight"] = self._clean_float(self._find_value_for_label(ocr_results, self.label_map["casting_weight"]))
        extracted["liquid_weight"] = self._clean_float(self._find_value_for_label(ocr_results, self.label_map["liquid_weight"]))
        extracted["qty"] = self._clean_float(self._find_value_for_label(ocr_results, self.label_map["qty"]))

        validated_data = ProductDetails(**extracted)
        return validated_data.model_dump()
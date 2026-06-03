import numpy as np
from app.core.logger import logger
from app.ocr.pipeline.s04_table_struct import GridStructure

class AnchorMapper:
    """Pipeline Stage 5: Maps OCR text blocks into physical table rows."""
    
    def process(self, ocr_results: list, grid: GridStructure) -> dict:
        logger.info("Mapping OCR text to physical grid rows...")
        
        if not ocr_results or not grid or not grid.all_h_coords:
            return {"unmapped": ocr_results} if ocr_results else {}

        boundaries = [0] + grid.all_h_coords + [grid.image_h]
        mapped_data = {i: [] for i in range(len(boundaries) - 1)}
        
        for item in ocr_results:
            bbox = item["bbox"]
            y_coords = [p[1] for p in bbox]
            x_coords = [p[0] for p in bbox]
            
            y_min = min(y_coords)
            y_max = max(y_coords)
            
            # FIXED: Use an "Upper Anchor" (25% from the top) instead of the dead center.
            # This prevents bottom-heavy text from falling into the row below!
            y_anchor = y_min + ((y_max - y_min) * 0.25)
            x_center = sum(x_coords) / 4.0
            
            item_with_centers = {
                "text": item["text"],
                "confidence": item["confidence"],
                "x_center": round(x_center, 2)
            }
            
            assigned = False
            for i in range(len(boundaries) - 1):
                if boundaries[i] <= y_anchor <= boundaries[i + 1]:
                    mapped_data[i].append(item_with_centers)
                    assigned = True
                    break
                    
            if not assigned:
                mapped_data.setdefault("unmapped", []).append(item_with_centers)

        # Sort items horizontally (left-to-right)
        for row_idx in mapped_data:
            if isinstance(mapped_data[row_idx], list):
                mapped_data[row_idx].sort(key=lambda x: x["x_center"])

        clean_mapped_data = {
            f"Row_{k:02d}": [item["text"] for item in v] 
            for k, v in mapped_data.items() if v
        }
        return clean_mapped_data
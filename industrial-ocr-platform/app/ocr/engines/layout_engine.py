from app.ocr.engines.base import BaseLayoutEngine
from app.ocr.pipeline.s04_table_struct import GridDetector
from app.core.logger import logger
import numpy as np
from typing import List, Dict, Any

class LayoutEngine(BaseLayoutEngine):
    """Layout engine responsible for Header/Footer/Table segmentation."""
    
    def __init__(self):
        self.grid_detector = GridDetector()

    def detect_layout(self, image: np.ndarray, ocr_results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Segments the OCR blocks on a page into Header, Footer, Table, and Body regions.
        """
        logger.info("Detecting layout regions on page...")
        
        h, w = image.shape[:2]
        
        # 1. Use the GridDetector to detect table boundaries
        try:
            grid = self.grid_detector.detect(image)
            table_bbox = grid.table_bbox  # (xmin, ymin, xmax, ymax)
            logger.info(f"Grid table boundary detected: {table_bbox}")
        except Exception as e:
            logger.warning(f"Grid table detection failed, using fallback bounds: {e}")
            # Fallback to middle region of page as table box
            table_bbox = (0, int(h * 0.15), w, int(h * 0.85))

        header_blocks = []
        footer_blocks = []
        table_blocks = []
        body_blocks = []

        t_xmin, t_ymin, t_xmax, t_ymax = table_bbox

        for item in ocr_results:
            bbox = item["bbox"]
            # Calculate centers
            x_coords = [p[0] for p in bbox]
            y_coords = [p[1] for p in bbox]
            
            cx = sum(x_coords) / 4.0
            cy = sum(y_coords) / 4.0

            # Segment regions using height thresholds
            if cy < h * 0.15:
                header_blocks.append(item)
            elif cy > h * 0.88:
                footer_blocks.append(item)
            elif t_ymin <= cy <= t_ymax and t_xmin <= cx <= t_xmax:
                table_blocks.append(item)
            else:
                body_blocks.append(item)

        logger.info(
            f"Layout segmentation: {len(header_blocks)} header, {len(footer_blocks)} footer, "
            f"{len(table_blocks)} table, {len(body_blocks)} body text blocks."
        )

        return {
            "table_bbox": table_bbox,
            "header": header_blocks,
            "footer": footer_blocks,
            "table": table_blocks,
            "body": body_blocks,
            "all_ocr": ocr_results
        }

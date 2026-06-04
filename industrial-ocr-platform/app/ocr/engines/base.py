from abc import ABC, abstractmethod
from typing import List, Dict, Tuple, Any
import numpy as np

class BaseOCREngine(ABC):
    @abstractmethod
    def extract_text_from_image(self, image: np.ndarray) -> List[Dict[str, Any]]:
        """
        Runs OCR on a single image.
        Returns a list of dictionaries, each containing:
          - "text": str
          - "bbox": List[List[float]] (4 points)
          - "confidence": float
        """
        pass

    @abstractmethod
    def extract_text_from_pdf(self, pdf_path: str) -> List[List[Dict[str, Any]]]:
        """
        Runs OCR on all pages of a PDF.
        Returns a list of pages, where each page contains a list of text blocks.
        """
        pass

class BaseLayoutEngine(ABC):
    @abstractmethod
    def detect_layout(self, image: np.ndarray, ocr_results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Segments the page into layout regions (header, footer, table, body).
        Returns a dictionary containing:
          - "table_bbox": Tuple[int, int, int, int] (xmin, ymin, xmax, ymax)
          - "header": List[dict]
          - "footer": List[dict]
          - "table": List[dict]
          - "body": List[dict]
          - "all_ocr": List[dict]
        """
        pass

class BaseLLMEngine(ABC):
    @abstractmethod
    def map_to_schema(self, structured_context: str, prompt_template: str) -> Dict[str, Any]:
        """
        Sends reconstructed layout context to LLM and returns structured JSON output.
        """
        pass

class BaseValidationEngine(ABC):
    @abstractmethod
    def validate(self, raw_data: Dict[str, Any]) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        """
        Validates the extracted data.
        Returns a tuple of:
          - validated_data: Dict[str, Any]
          - validation_report: Dict[str, Any]
        """
        pass

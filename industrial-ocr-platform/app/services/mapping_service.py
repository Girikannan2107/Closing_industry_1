from app.core.logger import logger
from typing import List, Dict, Any

class MappingService:
    """Service responsible for converting layout OCR data into structured LLM prompts."""
    
    def format_ocr_region(self, blocks: List[Dict[str, Any]]) -> str:
        """
        Sorts layout blocks geographically (top-to-bottom, left-to-right)
        and joins them into a natural-reading text layout.
        """
        if not blocks:
            return ""
            
        # Group text blocks by their Y-coordinate to form lines
        # First, sort all blocks by Y-coordinate of the center
        sorted_blocks = sorted(blocks, key=lambda b: (sum([p[1] for p in b["bbox"]]) / 4.0))
        
        lines = []
        current_line = []
        current_y = None
        
        for b in sorted_blocks:
            cy = sum([p[1] for p in b["bbox"]]) / 4.0
            if current_y is None:
                current_y = cy
                current_line.append(b)
            elif abs(cy - current_y) < 15:  # 15px line spacing tolerance
                current_line.append(b)
            else:
                # Sort the completed line horizontally (left-to-right)
                current_line.sort(key=lambda b: (sum([p[0] for p in b["bbox"]]) / 4.0))
                lines.append(" ".join([item["text"] for item in current_line]))
                current_line = [b]
                current_y = cy
                
        if current_line:
            current_line.sort(key=lambda b: (sum([p[0] for p in b["bbox"]]) / 4.0))
            lines.append(" ".join([item["text"] for item in current_line]))
            
        return "\n".join(lines)

    def generate_structured_context(self, layout_data: Dict[str, Any], page_num: int) -> str:
        """
        Converts layout regions (Header, Table, Body, Footer) of a page into a structured context.
        """
        header_text = self.format_ocr_region(layout_data.get("header", []))
        body_text = self.format_ocr_region(layout_data.get("body", []))
        table_text = self.format_ocr_region(layout_data.get("table", []))
        footer_text = self.format_ocr_region(layout_data.get("footer", []))

        context_parts = [f"=== PAGE {page_num} REGION SEGMENTATION ==="]
        
        if header_text:
            context_parts.append(f"--- HEADER ---\n{header_text}")
        if body_text:
            context_parts.append(f"--- BODY KEY-VALUES ---\n{body_text}")
        if table_text:
            context_parts.append(f"--- TABLE LOGS ---\n{table_text}")
        if footer_text:
            context_parts.append(f"--- FOOTER ---\n{footer_text}")
            
        return "\n\n".join(context_parts)

    def get_prompt_template(self) -> str:
        """
        Returns the prompt template detailing the exact Pydantic schema keys and constraints.
        """
        return """You are a high-precision data ingestion system for industrial manufacturing plants. 
You are given OCR texts extracted from a foundry production sheet, segmented into physical regions.

Your task is to parse the text and map it into the target JSON structure.

CRITICAL RULES:
1. Extract exact values from the text. NEVER guess, estimate, or extrapolate metrics.
2. NEVER write "Na", "N/A", "NaN", or "null" in the values. If a field, table cell, or value is missing, blank, or not mentioned, you MUST map it as an empty string "".
3. Ensure exact numeric precision for weights, temperatures, sequences, and quantities.
4. Output ONLY valid JSON matching the exact schema below. No markdown wrappers, no conversational text.
5. In the `table_data` list, ONLY include rows that actually exist in the "--- TABLE LOGS ---" section of the context. DO NOT generate empty placeholder rows. If the table is empty, return "table_data": [].

  Target JSON Schema:
  {{
    "product_details": {{
      "heat_no": "",
      "customer": "",
      "grade": "",
      "qty": 0.0,
      "casting_weight": 0.0,
      "liquid_weight": 0.0
    }},
    "qa_parameters": {{
      "pouring_temp": "",
      "hardness_range": "",
      "chemistry_fe": "",
      "chemistry_c": "",
      "chemistry_si": ""
    }},
    "inspection_parameters": {{
      "ultrasonic_test": "",
      "magnetic_particle": "",
      "visual_inspection": ""
    }},
    "pouring_details": {{
      "tapping_temperature": "",
      "ladle_temperature": "",
      "excess_metal_ingot_kg": ""
    }},
    "material_consumption": {{
      "scrap_metal_kg": "",
      "pig_iron_kg": "",
      "ferro_alloys_kg": ""
    }},
    "table_data": [
      {{
        "index": 1,
        "date": "",
        "heat_no": "",
        "item": "",
        "grade": "",
        "planned_pouring_weight": 0.0,
        "actual_liquid_poured_kg": 0.0,
        "pouring_time_sec": 0.0,
        "pouring_temperature": "",
        "pouring_observation": "",
        "weight_diff": "",
        "ladle_number": "",
        "tapping_sequence": 1,
        "pouring_sequence": 1
      }}
    ]
  }}

OCR Document Context:
{structured_context}
"""

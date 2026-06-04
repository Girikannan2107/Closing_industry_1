# test_prompt_generation.py
import cv2
import numpy as np
import fitz
from app.ocr.pipeline.s02_preproc import ImagePreprocessor
from app.ocr.engines.paddle_engine import PaddleEngine
from app.ocr.engines.layout_engine import LayoutEngine
from app.services.mapping_service import MappingService

pdf_path = "./storage/uploads/25162d00fa844c019c55ce8ed13c092a.pdf"
doc = fitz.open(pdf_path)
page = doc.load_page(0)
pix = page.get_pixmap(matrix=fitz.Matrix(300 / 72.0, 300 / 72.0))
img_array = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.h, pix.w, pix.n)
if pix.n == 4:
    img_array = cv2.cvtColor(img_array, cv2.COLOR_RGBA2BGR)
elif pix.n == 3:
    img_array = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)
doc.close()

preprocessor = ImagePreprocessor()
ocr_engine = PaddleEngine()
layout_engine = LayoutEngine()
mapping_service = MappingService()

processed_img = preprocessor.process(img_array)
ocr_results = ocr_engine.extract_text_from_image(processed_img)
layout_data = layout_engine.detect_layout(processed_img, ocr_results)
structured_context = mapping_service.generate_structured_context(layout_data, 1)

print("--- STRUCTURED CONTEXT ---")
print(structured_context)

prompt = mapping_service.get_prompt_template().format(structured_context=structured_context)
with open("generated_prompt.txt", "w", encoding="utf-8") as f:
    f.write(prompt)

print("Prompt successfully saved to generated_prompt.txt")

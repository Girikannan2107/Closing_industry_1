import cv2
import os
import json

from app.ocr.pipeline.s03_extraction import TextExtractor
from app.ocr.pipeline.s04_table_struct import GridDetector
from app.ocr.pipeline.s05_anchor_mapping import AnchorMapper

def test():
    input_path = "./storage/outputs/test_page_1_CLEANED.jpg"
    
    if not os.path.exists(input_path):
        print(f"❌ Could not find {input_path}.")
        return
        
    print(f"🚀 Loading cleaned image: {input_path}")
    image = cv2.imread(input_path)
    
    print("🧠 1. Running PaddleOCR...")
    text_extractor = TextExtractor()
    ocr_results = text_extractor.process(image)
    
    print("⚙️ 2. Running OpenCV Grid Detector...")
    # We are using the optimal defaults for horizontal rows (which found 42 bands!)
    # But we keep the relaxed vertical constraints so it catches faint columns
    grid_detector = GridDetector(
        v_border_min_ratio=0.05,
        v_min_score=1.0
    )
    grid = grid_detector.detect(image)
    
    print("🗺️ 3. Mapping Text to Grid Rows...")
    mapper = AnchorMapper()
    structured_data = mapper.process(ocr_results, grid)
    
    print("\n✅ Success! Here is your structured document data:\n")
    print("=" * 70)
    
    # Print the JSON beautifully
    print(json.dumps(structured_data, indent=4))
    
    print("=" * 70)

if __name__ == "__main__":
    test()
import cv2
import os
from app.ocr.pipeline.s03_extraction import TextExtractor

def test():
    input_path = "./storage/outputs/test_page_1_CLEANED.jpg"
    
    if not os.path.exists(input_path):
        print(f"❌ Could not find {input_path}. Please run Phase 7 first!")
        return
        
    print(f"🚀 Loading cleaned image: {input_path}")
    clean_image = cv2.imread(input_path)
    
    print("🧠 Booting PaddleOCR (this might take 10-20 seconds on the very first run as it downloads model weights)...")
    extractor = TextExtractor()
    
    print("⚙️ Extracting text and anchors...")
    results = extractor.process(clean_image)
    
    print(f"\n✅ Success! Found {len(results)} text blocks. Here are the first 15 detected items:")
    print("-" * 50)
    for res in results[:]:
        print(f"Score: [{res['confidence']:.4f}] | Text: {res['text']}")
    print("-" * 50)

if __name__ == "__main__":
    test()
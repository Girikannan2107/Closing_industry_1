import cv2
import os
from app.ocr.pipeline.s02_preproc import ImagePreprocessor

def test():
    input_path = "./storage/outputs/test_page_1.jpg"
    output_path = "./storage/outputs/test_page_1_CLEANED.jpg"
    
    if not os.path.exists(input_path):
        print(f"❌ Could not find {input_path}. Did you run Phase 6?")
        return
        
    print(f"🚀 Loading image: {input_path}")
    raw_image = cv2.imread(input_path)
    
    print("⚙️ Running OpenCV Preprocessing Pipeline (Denoise, CLAHE, Deskew)...")
    preprocessor = ImagePreprocessor()
    clean_image = preprocessor.process(raw_image)
    
    # Save the output
    cv2.imwrite(output_path, clean_image)
    print(f"✅ Success! Cleaned image saved to: {output_path}")
    print("👉 Open the original and the CLEANED version in your file explorer and compare the text clarity!")

if __name__ == "__main__":
    test()
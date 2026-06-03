import os
import cv2
from app.ocr.pipeline.s01_ingestion import PDFProcessor

def test():
    # Find the first PDF in your uploads folder
    upload_dir = "./storage/uploads/"
    pdf_files = [f for f in os.listdir(upload_dir) if f.endswith('.pdf')]
    
    if not pdf_files:
        print("❌ No PDFs found in storage/uploads/. Please upload one via Swagger first!")
        return
        
    target_pdf = os.path.join(upload_dir, pdf_files[0])
    print(f"🚀 Testing PDFProcessor on: {target_pdf}")
    
    # Initialize our new processor
    processor = PDFProcessor(dpi=300)
    
    # Run the conversion
    images = processor.convert_pdf_to_images(target_pdf)
    
    print(f"\n✅ Success! Extracted {len(images)} pages.")
    for i, img in enumerate(images):
        print(f"  -> Page {i+1} Image Shape: {img.shape} (Height, Width, Channels)")
        
    # Save the first page to disk just to visually prove it worked!
    test_output_path = "./storage/outputs/test_page_1.jpg"
    cv2.imwrite(test_output_path, images[0])
    print(f"\n📸 Saved a visual proof to: {test_output_path}")

if __name__ == "__main__":
    test()
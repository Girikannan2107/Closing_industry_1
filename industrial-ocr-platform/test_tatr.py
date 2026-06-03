import cv2
import os
from app.ocr.pipeline.s04_table_struct import TableStructureExtractor

def test():
    input_path = "./storage/outputs/test_page_1_CLEANED.jpg"
    output_path = "./storage/outputs/test_page_1_GRID.jpg"
    
    if not os.path.exists(input_path):
        print(f"❌ Could not find {input_path}.")
        return
        
    print(f"🚀 Loading cleaned image: {input_path}")
    image = cv2.imread(input_path)
    
    print("🧠 Booting Table Transformer (Downloading HuggingFace model on first run)...")
    extractor = TableStructureExtractor()
    
    print("⚙️ Detecting table rows and columns...")
    structure = extractor.process(image)
    
    # Let's draw the bounding boxes to prove it worked!
    # Draw Columns in BLUE
    if 'table column' in structure:
        for col in structure['table column']:
            xmin, ymin, xmax, ymax = map(int, col['bbox'])
            cv2.rectangle(image, (xmin, ymin), (xmax, ymax), (255, 0, 0), 3) # Blue box
            
    # Draw Rows in GREEN
    if 'table row' in structure:
        for row in structure['table row']:
            xmin, ymin, xmax, ymax = map(int, row['bbox'])
            cv2.rectangle(image, (xmin, ymin), (xmax, ymax), (0, 255, 0), 2) # Green box
            
    cv2.imwrite(output_path, image)
    print(f"\n✅ Success! Detected grid structure saved to: {output_path}")
    print("👉 Open the GRID image to visually verify the AI found the table columns and rows!")

if __name__ == "__main__":
    test()
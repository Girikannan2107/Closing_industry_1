import torch
import cv2
from PIL import Image
import numpy as np
from transformers import DetrImageProcessor, TableTransformerForObjectDetection
from app.core.logger import logger

class TATREngine:
    """Wrapper for Microsoft's Table Transformer (Structure Recognition)."""
    
    def __init__(self):
        logger.info("Initializing TATR Engine (Downloading weights if first run)...")
        self.model_name = "microsoft/table-transformer-structure-recognition"
        
        # Load the processor and model
        self.processor = DetrImageProcessor.from_pretrained(self.model_name)
        self.model = TableTransformerForObjectDetection.from_pretrained(self.model_name)
        self.model.eval() # Set model to evaluation (inference) mode
        
        # TATR Label Map
        self.id2label = self.model.config.id2label

    def extract_structure(self, image: np.ndarray, threshold: float = 0.6) -> dict:
        """
        Detects tables, rows, columns, and headers in the image.
        Returns a dictionary of labels and their bounding boxes.
        """
        logger.info("Running TATR inference for grid detection...")
        
        # OpenCV uses BGR, but HuggingFace/Pillow expects RGB
        image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        pil_image = Image.fromarray(image_rgb)
        
        # Prepare inputs
        inputs = self.processor(images=pil_image, return_tensors="pt")
        
        # Run inference without calculating gradients (saves memory)
        with torch.no_grad():
            outputs = self.model(**inputs)
            
        # Post-process to get bounding boxes scaled to the original image size
        target_sizes = torch.tensor([pil_image.size[::-1]]) # (height, width)
        results = self.processor.post_process_object_detection(
            outputs, threshold=threshold, target_sizes=target_sizes
        )[0]
        
        # Organize results by label (e.g., 'table row', 'table column')
        structure = {label: [] for label in self.id2label.values()}
        
        for score, label_id, box in zip(results["scores"], results["labels"], results["boxes"]):
            label_name = self.id2label[label_id.item()]
            # Convert box tensor to standard Python list [xmin, ymin, xmax, ymax]
            box_coords = [round(i, 2) for i in box.tolist()]
            
            structure[label_name].append({
                "bbox": box_coords,
                "confidence": round(score.item(), 4)
            })
            
        # Clean up empty lists
        structure = {k: v for k, v in structure.items() if len(v) > 0}
        
        logger.info(f"TATR detected: {', '.join([f'{len(v)} {k}s' for k, v in structure.items()])}")
        return structure
"""
Tooth Detector using YOLOv8
Detects and localizes individual teeth in dental X-rays
"""

import os
import numpy as np
from PIL import Image
from typing import List, Dict, Optional, Tuple
from pathlib import Path

# Try to import ultralytics, gracefully handle if not available
try:
    from ultralytics import YOLO
    YOLO_AVAILABLE = True
except ImportError:
    YOLO_AVAILABLE = False
    print("Warning: ultralytics not installed. Tooth detection will use fallback method.")


# Tooth numbering based on FDI World Dental Federation notation
# Quadrant 1: Upper Right (11-18), Quadrant 2: Upper Left (21-28)
# Quadrant 3: Lower Left (31-38), Quadrant 4: Lower Right (41-48)
TOOTH_NAMES = {
    # Upper Right
    11: "Upper Right Central Incisor",
    12: "Upper Right Lateral Incisor", 
    13: "Upper Right Canine",
    14: "Upper Right First Premolar",
    15: "Upper Right Second Premolar",
    16: "Upper Right First Molar",
    17: "Upper Right Second Molar",
    18: "Upper Right Third Molar (Wisdom)",
    # Upper Left
    21: "Upper Left Central Incisor",
    22: "Upper Left Lateral Incisor",
    23: "Upper Left Canine",
    24: "Upper Left First Premolar",
    25: "Upper Left Second Premolar",
    26: "Upper Left First Molar",
    27: "Upper Left Second Molar",
    28: "Upper Left Third Molar (Wisdom)",
    # Lower Left
    31: "Lower Left Central Incisor",
    32: "Lower Left Lateral Incisor",
    33: "Lower Left Canine",
    34: "Lower Left First Premolar",
    35: "Lower Left Second Premolar",
    36: "Lower Left First Molar",
    37: "Lower Left Second Molar",
    38: "Lower Left Third Molar (Wisdom)",
    # Lower Right
    41: "Lower Right Central Incisor",
    42: "Lower Right Lateral Incisor",
    43: "Lower Right Canine",
    44: "Lower Right First Premolar",
    45: "Lower Right Second Premolar",
    46: "Lower Right First Molar",
    47: "Lower Right Second Molar",
    48: "Lower Right Third Molar (Wisdom)",
}

# Common dental classes for detection
DENTAL_CLASSES = [
    "tooth",
    "cavity",
    "filling",
    "crown",
    "root_canal",
    "implant",
    "wisdom_tooth",
    "decay",
    "calculus",
    "periapical_lesion"
]


class ToothDetector:
    """
    Tooth detection using YOLOv8 or fallback grid-based method
    """
    
    def __init__(self, model_path: Optional[str] = None):
        self.model = None
        self.use_yolo = False
        
        if YOLO_AVAILABLE:
            try:
                # Try to load a pre-trained dental model or use base YOLOv8
                if model_path and os.path.exists(model_path):
                    self.model = YOLO(model_path)
                else:
                    # Use YOLOv8 nano for general object detection
                    # In production, you'd use a dental-specific model
                    self.model = YOLO("yolov8n.pt")
                self.use_yolo = True
                print("YOLO model loaded successfully")
            except Exception as e:
                print(f"Failed to load YOLO model: {e}")
                self.use_yolo = False
    
    def detect_teeth(self, image: Image.Image, confidence_threshold: float = 0.3) -> List[Dict]:
        """
        Detect teeth in the image
        Returns list of detected teeth with bounding boxes
        """
        if self.use_yolo and self.model:
            return self._detect_with_yolo(image, confidence_threshold)
        else:
            return self._detect_with_grid(image)
    
    def _detect_with_yolo(self, image: Image.Image, confidence_threshold: float) -> List[Dict]:
        """
        Use YOLO model for tooth detection
        """
        # Convert PIL to numpy
        img_array = np.array(image)
        
        # Run inference
        results = self.model(img_array, conf=confidence_threshold, verbose=False)
        
        detected_teeth = []
        
        for result in results:
            boxes = result.boxes
            if boxes is not None:
                for i, box in enumerate(boxes):
                    x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                    conf = float(box.conf[0])
                    cls = int(box.cls[0])
                    
                    # Get class name
                    class_name = result.names.get(cls, "tooth")
                    
                    detected_teeth.append({
                        "type": "tooth",
                        "class": class_name,
                        "bbox": [int(x1), int(y1), int(x2 - x1), int(y2 - y1)],
                        "confidence": conf,
                        "center": (int((x1 + x2) / 2), int((y1 + y2) / 2)),
                        "tooth_number": self._estimate_tooth_number(
                            int((x1 + x2) / 2), 
                            int((y1 + y2) / 2),
                            image.size
                        )
                    })
        
        return detected_teeth
    
    def _detect_with_grid(self, image: Image.Image) -> List[Dict]:
        """
        Fallback: Use grid-based detection for dental panoramic X-rays
        Divides the image into regions corresponding to typical tooth positions
        """
        width, height = image.size
        detected_teeth = []
        
        # For panoramic X-rays, teeth are typically arranged in an arch
        # Upper teeth in top half, lower teeth in bottom half
        # We'll create approximate regions
        
        # Number of teeth per quadrant (including wisdom teeth)
        teeth_per_quadrant = 8
        
        # Calculate cell dimensions
        cell_width = width // (teeth_per_quadrant * 2)
        cell_height = height // 2
        
        # Upper teeth (from right to left in patient's perspective)
        for i in range(teeth_per_quadrant * 2):
            x = i * cell_width
            y = 0
            
            # Determine quadrant and tooth number
            if i < teeth_per_quadrant:
                # Upper right (quadrant 1)
                tooth_num = 18 - i
            else:
                # Upper left (quadrant 2)
                tooth_num = 21 + (i - teeth_per_quadrant)
            
            detected_teeth.append({
                "type": "tooth",
                "class": "tooth",
                "bbox": [x, y, cell_width, cell_height],
                "confidence": 0.5,  # Lower confidence for grid-based
                "center": (x + cell_width // 2, y + cell_height // 2),
                "tooth_number": tooth_num,
                "tooth_name": TOOTH_NAMES.get(tooth_num, f"Tooth {tooth_num}"),
                "detection_method": "grid"
            })
        
        # Lower teeth
        for i in range(teeth_per_quadrant * 2):
            x = i * cell_width
            y = cell_height
            
            if i < teeth_per_quadrant:
                # Lower right (quadrant 4)
                tooth_num = 48 - i
            else:
                # Lower left (quadrant 3)
                tooth_num = 31 + (i - teeth_per_quadrant)
            
            detected_teeth.append({
                "type": "tooth",
                "class": "tooth",
                "bbox": [x, y, cell_width, cell_height],
                "confidence": 0.5,
                "center": (x + cell_width // 2, y + cell_height // 2),
                "tooth_number": tooth_num,
                "tooth_name": TOOTH_NAMES.get(tooth_num, f"Tooth {tooth_num}"),
                "detection_method": "grid"
            })
        
        return detected_teeth
    
    def _estimate_tooth_number(self, x: int, y: int, image_size: Tuple[int, int]) -> int:
        """
        Estimate FDI tooth number based on position in image
        """
        width, height = image_size
        
        # Determine quadrant
        is_upper = y < height / 2
        is_right = x > width / 2  # Patient's right = viewer's left
        
        # Determine position within quadrant (1-8)
        if is_right:
            pos_in_quadrant = int((width - x) / (width / 2) * 8) + 1
        else:
            pos_in_quadrant = int(x / (width / 2) * 8) + 1
        
        pos_in_quadrant = max(1, min(8, pos_in_quadrant))
        
        # Calculate tooth number
        if is_upper and is_right:
            return 10 + pos_in_quadrant  # 11-18
        elif is_upper and not is_right:
            return 20 + pos_in_quadrant  # 21-28
        elif not is_upper and not is_right:
            return 30 + pos_in_quadrant  # 31-38
        else:
            return 40 + pos_in_quadrant  # 41-48


def analyze_tooth_region(
    image: Image.Image,
    bbox: List[int],
    classifier_fn
) -> Dict:
    """
    Analyze a specific tooth region using the classifier function
    
    Args:
        image: Full dental image
        bbox: Bounding box [x, y, width, height]
        classifier_fn: Function that takes a PIL image and returns predictions
    
    Returns:
        Analysis results for the tooth region
    """
    x, y, w, h = bbox
    
    # Add padding around the tooth
    padding = int(min(w, h) * 0.1)
    x1 = max(0, x - padding)
    y1 = max(0, y - padding)
    x2 = min(image.width, x + w + padding)
    y2 = min(image.height, y + h + padding)
    
    # Crop the tooth region
    tooth_image = image.crop((x1, y1, x2, y2))
    
    # Resize to standard size for classifier
    tooth_image = tooth_image.resize((224, 224), Image.Resampling.LANCZOS)
    
    # Run classification
    predictions = classifier_fn(tooth_image)
    
    return {
        "bbox": bbox,
        "predictions": predictions
    }


def get_tooth_info(tooth_number: int) -> Dict:
    """
    Get detailed information about a tooth based on its FDI number
    """
    name = TOOTH_NAMES.get(tooth_number, f"Tooth {tooth_number}")
    
    # Determine tooth type
    unit = tooth_number % 10
    if unit in [1, 2]:
        tooth_type = "Incisor"
        description = "Front teeth used for cutting food"
    elif unit == 3:
        tooth_type = "Canine"
        description = "Pointed teeth used for tearing food"
    elif unit in [4, 5]:
        tooth_type = "Premolar"
        description = "Teeth with flat surfaces for crushing food"
    elif unit in [6, 7]:
        tooth_type = "Molar"
        description = "Large back teeth for grinding food"
    elif unit == 8:
        tooth_type = "Third Molar (Wisdom Tooth)"
        description = "Last teeth to emerge, often require monitoring or extraction"
    else:
        tooth_type = "Unknown"
        description = ""
    
    # Determine quadrant
    quadrant = tooth_number // 10
    quadrant_names = {
        1: "Upper Right",
        2: "Upper Left",
        3: "Lower Left",
        4: "Lower Right"
    }
    
    return {
        "number": tooth_number,
        "name": name,
        "type": tooth_type,
        "quadrant": quadrant_names.get(quadrant, "Unknown"),
        "description": description,
        "is_wisdom_tooth": unit == 8
    }


# Global detector instance
_detector: Optional[ToothDetector] = None


def get_tooth_detector() -> ToothDetector:
    """Get or create the global tooth detector instance"""
    global _detector
    if _detector is None:
        _detector = ToothDetector()
    return _detector


def detect_teeth_in_image(image: Image.Image) -> Dict:
    """
    Main function to detect all teeth in a dental image
    """
    detector = get_tooth_detector()
    teeth = detector.detect_teeth(image)
    
    # Add tooth info to each detection
    for tooth in teeth:
        if "tooth_number" in tooth:
            tooth["tooth_info"] = get_tooth_info(tooth["tooth_number"])
    
    return {
        "teeth_detected": len(teeth),
        "teeth": teeth,
        "detection_method": "yolo" if detector.use_yolo else "grid"
    }


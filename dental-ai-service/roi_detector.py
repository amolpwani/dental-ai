"""
ROI (Region of Interest) Detector
Detects circles, rectangles, and other markings drawn by doctors on dental X-rays
"""

import cv2
import numpy as np
from PIL import Image
from typing import List, Dict, Tuple, Optional


def pil_to_cv2(pil_image: Image.Image) -> np.ndarray:
    """Convert PIL Image to OpenCV format (BGR)"""
    rgb = np.array(pil_image.convert("RGB"))
    return cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)


def cv2_to_pil(cv2_image: np.ndarray) -> Image.Image:
    """Convert OpenCV image (BGR) to PIL Image"""
    rgb = cv2.cvtColor(cv2_image, cv2.COLOR_BGR2RGB)
    return Image.fromarray(rgb)


def detect_colored_markings(image: np.ndarray) -> List[Dict]:
    """
    Detect colored markings (red, blue, green circles/shapes) drawn by doctors
    Returns list of detected regions with their bounding boxes
    """
    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
    detected_regions = []
    
    # Color ranges for common marking colors
    color_ranges = {
        "red": [
            (np.array([0, 100, 100]), np.array([10, 255, 255])),      # Lower red
            (np.array([160, 100, 100]), np.array([180, 255, 255]))    # Upper red
        ],
        "blue": [
            (np.array([100, 100, 100]), np.array([130, 255, 255]))
        ],
        "green": [
            (np.array([40, 100, 100]), np.array([80, 255, 255]))
        ],
        "yellow": [
            (np.array([20, 100, 100]), np.array([35, 255, 255]))
        ]
    }
    
    for color_name, ranges in color_ranges.items():
        mask = np.zeros(hsv.shape[:2], dtype=np.uint8)
        
        for lower, upper in ranges:
            color_mask = cv2.inRange(hsv, lower, upper)
            mask = cv2.bitwise_or(mask, color_mask)
        
        # Clean up the mask
        kernel = np.ones((5, 5), np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
        
        # Find contours
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        for contour in contours:
            area = cv2.contourArea(contour)
            if area > 500:  # Minimum area threshold
                x, y, w, h = cv2.boundingRect(contour)
                
                # Expand bounding box slightly to include the marked region
                padding = 10
                x = max(0, x - padding)
                y = max(0, y - padding)
                w = min(image.shape[1] - x, w + 2 * padding)
                h = min(image.shape[0] - y, h + 2 * padding)
                
                detected_regions.append({
                    "type": "colored_marking",
                    "color": color_name,
                    "bbox": [x, y, w, h],
                    "area": area,
                    "center": (x + w // 2, y + h // 2)
                })
    
    return detected_regions


def detect_circles(image: np.ndarray) -> List[Dict]:
    """
    Detect circular markings using Hough Circle Transform
    Works for pencil/pen circles drawn by doctors
    """
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    
    # Apply Gaussian blur to reduce noise
    blurred = cv2.GaussianBlur(gray, (9, 9), 2)
    
    # Detect circles using Hough Transform
    circles = cv2.HoughCircles(
        blurred,
        cv2.HOUGH_GRADIENT,
        dp=1,
        minDist=50,
        param1=50,
        param2=30,
        minRadius=20,
        maxRadius=200
    )
    
    detected_regions = []
    
    if circles is not None:
        circles = np.around(circles).astype(np.int32)  # Use int32 to avoid overflow
        for circle in circles[0, :]:
            x, y, r = int(circle[0]), int(circle[1]), int(circle[2])
            
            # Validate values to prevent overflow
            if x < 0 or y < 0 or r <= 0:
                continue
            if x >= image.shape[1] or y >= image.shape[0]:
                continue
            
            # Create bounding box from circle
            bbox_x = max(0, x - r)
            bbox_y = max(0, y - r)
            bbox_w = min(image.shape[1] - bbox_x, 2 * r)
            bbox_h = min(image.shape[0] - bbox_y, 2 * r)
            
            # Ensure valid dimensions
            if bbox_w <= 0 or bbox_h <= 0:
                continue
            
            detected_regions.append({
                "type": "circle",
                "center": (x, y),
                "radius": r,
                "bbox": [bbox_x, bbox_y, bbox_w, bbox_h]
            })
    
    return detected_regions


def detect_rectangular_markings(image: np.ndarray) -> List[Dict]:
    """
    Detect rectangular markings/boxes drawn around teeth
    """
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    
    # Edge detection
    edges = cv2.Canny(gray, 50, 150)
    
    # Dilate to connect broken edges
    kernel = np.ones((3, 3), np.uint8)
    edges = cv2.dilate(edges, kernel, iterations=1)
    
    # Find contours
    contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    
    detected_regions = []
    
    for contour in contours:
        # Approximate contour to polygon
        epsilon = 0.02 * cv2.arcLength(contour, True)
        approx = cv2.approxPolyDP(contour, epsilon, True)
        
        # Check if it's roughly rectangular (4 vertices)
        if len(approx) == 4:
            area = cv2.contourArea(contour)
            if area > 1000:  # Minimum area
                x, y, w, h = cv2.boundingRect(contour)
                aspect_ratio = float(w) / h
                
                # Filter for reasonable aspect ratios
                if 0.3 < aspect_ratio < 3.0:
                    detected_regions.append({
                        "type": "rectangle",
                        "bbox": [x, y, w, h],
                        "area": area
                    })
    
    return detected_regions


def crop_region(image: Image.Image, bbox: List[int], padding: int = 5) -> Optional[Image.Image]:
    """
    Crop a region from the image with optional padding
    bbox format: [x, y, width, height]
    Returns None if the region is invalid
    """
    x, y, w, h = bbox
    img_width, img_height = image.size
    
    # Validate input values
    if w <= 0 or h <= 0:
        return None
    
    # Add padding
    x1 = max(0, x - padding)
    y1 = max(0, y - padding)
    x2 = min(img_width, x + w + padding)
    y2 = min(img_height, y + h + padding)
    
    # Ensure valid crop coordinates
    if x2 <= x1 or y2 <= y1:
        return None
    
    # Ensure minimum size
    if (x2 - x1) < 10 or (y2 - y1) < 10:
        return None
    
    return image.crop((x1, y1, x2, y2))


def detect_all_roi(pil_image: Image.Image) -> Dict:
    """
    Main function to detect all regions of interest in a dental X-ray
    Returns detected regions and metadata
    """
    cv2_image = pil_to_cv2(pil_image)
    
    all_regions = []
    
    # Detect colored markings (most common for digital annotations)
    colored = detect_colored_markings(cv2_image)
    all_regions.extend(colored)
    
    # Detect circles (pen/pencil markings)
    circles = detect_circles(cv2_image)
    all_regions.extend(circles)
    
    # Detect rectangles
    rectangles = detect_rectangular_markings(cv2_image)
    all_regions.extend(rectangles)
    
    # Remove duplicates (overlapping regions)
    filtered_regions = filter_overlapping_regions(all_regions)
    
    return {
        "has_markings": len(filtered_regions) > 0,
        "regions": filtered_regions,
        "total_detected": len(filtered_regions)
    }


def filter_overlapping_regions(regions: List[Dict], iou_threshold: float = 0.5) -> List[Dict]:
    """
    Remove overlapping regions, keeping the one with larger area
    """
    if len(regions) <= 1:
        return regions
    
    # Calculate area for regions that don't have it
    for region in regions:
        if "area" not in region:
            bbox = region.get("bbox", [0, 0, 0, 0])
            region["area"] = bbox[2] * bbox[3]  # width * height
    
    # Sort by area (descending)
    sorted_regions = sorted(regions, key=lambda r: r.get("area", 0), reverse=True)
    
    filtered = []
    for region in sorted_regions:
        bbox = region["bbox"]
        is_duplicate = False
        
        for existing in filtered:
            existing_bbox = existing["bbox"]
            iou = calculate_iou(bbox, existing_bbox)
            if iou > iou_threshold:
                is_duplicate = True
                break
        
        if not is_duplicate:
            filtered.append(region)
    
    return filtered


def calculate_iou(bbox1: List[int], bbox2: List[int]) -> float:
    """
    Calculate Intersection over Union for two bounding boxes
    bbox format: [x, y, width, height]
    """
    x1, y1, w1, h1 = bbox1
    x2, y2, w2, h2 = bbox2
    
    # Convert to x1, y1, x2, y2 format
    box1 = [x1, y1, x1 + w1, y1 + h1]
    box2 = [x2, y2, x2 + w2, y2 + h2]
    
    # Calculate intersection
    inter_x1 = max(box1[0], box2[0])
    inter_y1 = max(box1[1], box2[1])
    inter_x2 = min(box1[2], box2[2])
    inter_y2 = min(box1[3], box2[3])
    
    if inter_x2 < inter_x1 or inter_y2 < inter_y1:
        return 0.0
    
    inter_area = (inter_x2 - inter_x1) * (inter_y2 - inter_y1)
    
    # Calculate union
    area1 = w1 * h1
    area2 = w2 * h2
    union_area = area1 + area2 - inter_area
    
    return inter_area / union_area if union_area > 0 else 0.0


def draw_detections(pil_image: Image.Image, regions: List[Dict]) -> Image.Image:
    """
    Draw detected regions on the image for visualization
    """
    cv2_image = pil_to_cv2(pil_image)
    
    colors = {
        "colored_marking": (0, 255, 0),    # Green
        "circle": (255, 0, 0),              # Blue (BGR)
        "rectangle": (0, 255, 255),         # Yellow
        "tooth": (255, 0, 255)              # Magenta
    }
    
    for region in regions:
        region_type = region.get("type", "unknown")
        color = colors.get(region_type, (255, 255, 255))
        bbox = region["bbox"]
        
        x, y, w, h = bbox
        cv2.rectangle(cv2_image, (x, y), (x + w, y + h), color, 2)
        
        # Add label
        label = region_type
        if "color" in region:
            label = f"{region['color']} {label}"
        
        cv2.putText(cv2_image, label, (x, y - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)
    
    return cv2_to_pil(cv2_image)


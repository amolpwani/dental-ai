"""
Dental AI Service - Multi-Model Analysis Pipeline
Provides comprehensive dental X-ray analysis with:
- ROI/marking detection (circles, rectangles drawn by doctors)
- Individual tooth detection and localization
- Per-region and per-tooth condition classification
- Overall dental health assessment
"""

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from transformers import AutoImageProcessor, SiglipForImageClassification
from PIL import Image
import torch
import io
import base64
from typing import List, Dict, Optional
import traceback

# Local modules
from roi_detector import detect_all_roi, crop_region, draw_detections
from tooth_detector import detect_teeth_in_image, get_tooth_info, analyze_tooth_region

# Classification model for dental conditions
CLASSIFICATION_MODEL = "prithivMLmods/tooth-agenesis-siglip2"

app = FastAPI(
    title="Dental AI Service",
    description="Advanced dental X-ray analysis with multi-model pipeline",
    version="2.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"]
)

# Load classification model
print("Loading dental classification model...")
processor = AutoImageProcessor.from_pretrained(CLASSIFICATION_MODEL)
model = SiglipForImageClassification.from_pretrained(CLASSIFICATION_MODEL)
model.eval()
print("Classification model loaded successfully")


def classify_image(image: Image.Image) -> List[Dict]:
    """
    Classify a dental image using the SigLIP model
    Returns list of conditions with probabilities
    """
    # Ensure image is RGB
    if image.mode != "RGB":
        image = image.convert("RGB")
    
    # Resize if too small
    min_size = 224
    if image.width < min_size or image.height < min_size:
        ratio = max(min_size / image.width, min_size / image.height)
        new_size = (int(image.width * ratio), int(image.height * ratio))
        image = image.resize(new_size, Image.Resampling.LANCZOS)
    
    # Process image
    inputs = processor(images=image, return_tensors="pt")
    
    with torch.no_grad():
        outputs = model(**inputs)
        probs = torch.softmax(outputs.logits[0], dim=-1)
    
    predictions = []
    for i, prob in enumerate(probs):
        predictions.append({
            "condition": model.config.id2label[i],
            "probability": float(prob)
        })
    
    # Sort by probability descending
    predictions.sort(key=lambda x: x["probability"], reverse=True)
    
    return predictions


def analyze_full_image(image: Image.Image) -> Dict:
    """
    Perform full image analysis
    """
    predictions = classify_image(image)
    
    # Determine severity based on top prediction
    top_pred = predictions[0] if predictions else None
    severity = "low"
    if top_pred:
        if top_pred["probability"] >= 0.7:
            severity = "high"
        elif top_pred["probability"] >= 0.4:
            severity = "medium"
    
    return {
        "predictions": predictions,
        "top_condition": top_pred["condition"] if top_pred else None,
        "top_probability": top_pred["probability"] if top_pred else 0,
        "severity": severity
    }


def analyze_marked_regions(image: Image.Image, regions: List[Dict]) -> List[Dict]:
    """
    Analyze each marked region separately
    """
    analyzed_regions = []
    
    for region in regions:
        bbox = region["bbox"]
        
        try:
            # Crop the region
            cropped = crop_region(image, bbox, padding=10)
            
            # Skip if crop failed
            if cropped is None:
                continue
            
            # Classify the cropped region
            predictions = classify_image(cropped)
            
            analyzed_regions.append({
                **region,
                "analysis": {
                    "predictions": predictions[:5],  # Top 5 predictions
                    "top_condition": predictions[0]["condition"] if predictions else None,
                    "top_probability": predictions[0]["probability"] if predictions else 0
                }
            })
        except Exception as e:
            print(f"Error analyzing region {bbox}: {e}")
            continue
    
    return analyzed_regions


def generate_recommendation(
    full_analysis: Dict,
    roi_analysis: Optional[Dict],
    tooth_analysis: Optional[Dict]
) -> Dict:
    """
    Generate patient-friendly recommendation based on all analyses
    """
    # Collect all significant findings
    findings = []
    
    # From full image analysis
    if full_analysis["top_probability"] >= 0.3:
        findings.append({
            "source": "full_image",
            "condition": full_analysis["top_condition"],
            "probability": full_analysis["top_probability"]
        })
    
    # From marked regions
    if roi_analysis and roi_analysis.get("has_markings"):
        for region in roi_analysis.get("analyzed_regions", []):
            if region.get("analysis", {}).get("top_probability", 0) >= 0.3:
                findings.append({
                    "source": "marked_region",
                    "condition": region["analysis"]["top_condition"],
                    "probability": region["analysis"]["top_probability"],
                    "region_type": region.get("type"),
                    "region_color": region.get("color")
                })
    
    # Determine urgency level
    max_prob = max([f["probability"] for f in findings]) if findings else 0
    serious_conditions = ["Caries", "Gingivitis", "Calculus"]
    has_serious = any(
        f["condition"] in serious_conditions and f["probability"] >= 0.5
        for f in findings
    )
    
    if max_prob >= 0.7 and has_serious:
        urgency = "urgent"
        title = "Immediate Dental Attention Recommended"
        message = "Our AI has detected significant dental concerns that require prompt professional evaluation."
        action = "Book Appointment Now"
    elif max_prob >= 0.5 or has_serious:
        urgency = "soon"
        title = "Schedule a Dental Checkup Soon"
        message = "We've identified some areas that should be examined by a dentist in the near future."
        action = "Schedule Checkup"
    elif max_prob >= 0.2:
        urgency = "routine"
        title = "Routine Dental Care Recommended"
        message = "Minor findings detected. Continue regular dental care and schedule your routine checkup."
        action = "Schedule Routine Visit"
    else:
        urgency = "healthy"
        title = "Your Teeth Look Healthy!"
        message = "No significant concerns detected. Keep up with your regular dental hygiene routine."
        action = "Schedule Next Checkup"
    
    return {
        "urgency": urgency,
        "title": title,
        "message": message,
        "action": action,
        "findings_count": len(findings),
        "max_probability": max_prob,
        "has_marked_regions": roi_analysis.get("has_markings", False) if roi_analysis else False
    }


@app.post("/analyze")
async def analyze(images: List[UploadFile] = File(...)):
    """
    Analyze dental X-ray images with comprehensive multi-model pipeline
    
    Returns:
    - Full image analysis
    - ROI/marking detection and analysis
    - Per-tooth detection (if applicable)
    - Overall recommendation
    """
    results = []
    
    for file in images:
        try:
            # Read and open image
            content = await file.read()
            image = Image.open(io.BytesIO(content)).convert("RGB")
            
            # 1. Full image classification
            full_analysis = analyze_full_image(image)
            
            # 2. Detect marked regions (circles, rectangles, colored markings)
            roi_detection = detect_all_roi(image)
            
            # 3. Analyze marked regions if found
            analyzed_regions = []
            if roi_detection["has_markings"]:
                analyzed_regions = analyze_marked_regions(image, roi_detection["regions"])
            
            roi_analysis = {
                **roi_detection,
                "analyzed_regions": analyzed_regions
            }
            
            # 4. Detect individual teeth
            tooth_detection = detect_teeth_in_image(image)
            
            # 5. Generate recommendation
            recommendation = generate_recommendation(
                full_analysis,
                roi_analysis,
                tooth_detection
            )
            
            # 6. Build response
            result = {
                "filename": file.filename,
                "image_size": {"width": image.width, "height": image.height},
                
                # Full image analysis
                "full_analysis": full_analysis,
                
                # Marked regions analysis
                "roi_analysis": roi_analysis,
                
                # Tooth detection
                "tooth_detection": {
                    "teeth_detected": tooth_detection["teeth_detected"],
                    "detection_method": tooth_detection["detection_method"],
                    "teeth": tooth_detection["teeth"][:10]  # Limit to first 10 for response size
                },
                
                # Overall recommendation
                "recommendation": recommendation,
                
                # Legacy format for backward compatibility
                "predictions": full_analysis["predictions"]
            }
            
            results.append(result)
            
        except Exception as e:
            traceback.print_exc()
            results.append({
                "filename": file.filename,
                "error": str(e),
                "predictions": []
            })
    
    return {"results": results}


@app.post("/analyze-region")
async def analyze_region(
    image: UploadFile = File(...),
    x: int = 0,
    y: int = 0,
    width: int = 0,
    height: int = 0
):
    """
    Analyze a specific region of a dental X-ray
    Useful for analyzing doctor-specified areas
    """
    try:
        content = await image.read()
        pil_image = Image.open(io.BytesIO(content)).convert("RGB")
        
        # If no region specified, analyze full image
        if width == 0 or height == 0:
            width = pil_image.width
            height = pil_image.height
        
        # Crop region
        cropped = crop_region(pil_image, [x, y, width, height])
        
        # Analyze
        predictions = classify_image(cropped)
        
        return {
            "region": {"x": x, "y": y, "width": width, "height": height},
            "predictions": predictions,
            "top_condition": predictions[0]["condition"] if predictions else None,
            "top_probability": predictions[0]["probability"] if predictions else 0
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/detect-markings")
async def detect_markings(image: UploadFile = File(...)):
    """
    Detect doctor's markings (circles, rectangles, colored annotations) on X-ray
    """
    try:
        content = await image.read()
        pil_image = Image.open(io.BytesIO(content)).convert("RGB")
        
        # Detect ROIs
        roi_detection = detect_all_roi(pil_image)
        
        # Create annotated image
        if roi_detection["has_markings"]:
            annotated = draw_detections(pil_image, roi_detection["regions"])
            
            # Convert to base64 for response
            buffer = io.BytesIO()
            annotated.save(buffer, format="PNG")
            annotated_base64 = base64.b64encode(buffer.getvalue()).decode()
        else:
            annotated_base64 = None
        
        return {
            **roi_detection,
            "annotated_image": annotated_base64
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/detect-teeth")
async def detect_teeth(image: UploadFile = File(...)):
    """
    Detect and localize individual teeth in the X-ray
    """
    try:
        content = await image.read()
        pil_image = Image.open(io.BytesIO(content)).convert("RGB")
        
        # Detect teeth
        tooth_detection = detect_teeth_in_image(pil_image)
        
        return tooth_detection
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "model": CLASSIFICATION_MODEL,
        "version": "2.0.0",
        "features": [
            "full_image_classification",
            "roi_detection",
            "marking_detection",
            "tooth_detection",
            "per_region_analysis"
        ]
    }


@app.get("/tooth-info/{tooth_number}")
async def tooth_info(tooth_number: int):
    """
    Get information about a specific tooth by FDI number
    """
    if tooth_number < 11 or tooth_number > 48:
        raise HTTPException(status_code=400, detail="Invalid tooth number. Use FDI notation (11-48)")
    
    return get_tooth_info(tooth_number)

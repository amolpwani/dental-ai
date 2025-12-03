
import fetch from "node-fetch";
import FormData from "form-data";
import fs from "fs";

export async function analyzeImages(imageInfos) {
  const form = new FormData();
  imageInfos.forEach(img => {
    form.append("images", fs.createReadStream(img.path));
  });

  const res = await fetch("http://localhost:8000/analyze", {
    method: "POST",
    body: form,
    headers: form.getHeaders()
  });

  const data = await res.json();
  
  return imageInfos.map((img, idx) => {
    const result = data.results[idx];
    
    // Handle both old and new API response formats
    return {
      imageId: img.id,
      
      // Legacy format (backward compatible)
      probabilities: result.predictions || result.full_analysis?.predictions || [],
      
      // New enhanced analysis
      fullAnalysis: result.full_analysis || null,
      roiAnalysis: result.roi_analysis || null,
      toothDetection: result.tooth_detection || null,
      recommendation: result.recommendation || null,
      
      // Heatmap regions (placeholder for future)
      heatmapRegions: []
    };
  });
}

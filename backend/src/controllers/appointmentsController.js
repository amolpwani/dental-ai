
import { createAppointment, getAppointment, updateAppointment } 
  from "../models/appointmentStore.js";
import { analyzeImages } from "../services/aiEngine.js";

export async function createAppointmentHandler(req, res) {
  try {
    const { patientName, patientEmail, notes } = req.body;
    const images = (req.files || []).map((f, i) => ({
      id: `${Date.now()}_${i}`,
      path: f.path,
      url: `/uploads/${f.filename}`,
      aiResult: null
    }));

    let appt = createAppointment({ patientName, patientEmail, notes, images });
    const aiResults = await analyzeImages(images);

    const enriched = appt.images.map(img => ({
      ...img,
      aiResult: aiResults.find(r => r.imageId === img.id)
    }));
    appt = updateAppointment(appt.id, { images: enriched });

    res.status(201).json(appt);
  } catch (err) {
    console.error(err);
    res.status(500).json({ error: "error" });
  }
}

export function getAppointmentHandler(req, res) {
  const appt = getAppointment(req.params.id);
  if (!appt) return res.status(404).json({ error: "not found" });
  res.json(appt);
}

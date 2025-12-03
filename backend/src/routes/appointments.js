
import express from "express";
import multer from "multer";
import path from "path";
import { fileURLToPath } from "url";
import { createAppointmentHandler, getAppointmentHandler } 
  from "../controllers/appointmentsController.js";

const router = express.Router();
const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

const storage = multer.diskStorage({
  destination: path.join(__dirname, "../../uploads"),
  filename: (req, file, cb) => {
    cb(null, `${Date.now()}_${file.originalname.replace(/\s+/g, "_")}`);
  }
});
const upload = multer({ storage });

router.post("/", upload.array("images", 10), createAppointmentHandler);
router.get("/:id", getAppointmentHandler);

export default router;

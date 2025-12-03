
import express from "express";
import cors from "cors";
import path from "path";
import { fileURLToPath } from "url";
import appointmentsRouter from "./routes/appointments.js";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

const app = express();
app.use(cors());
app.use(express.json());
app.use("/uploads", express.static(path.join(__dirname, "../uploads")));
app.use("/api/appointments", appointmentsRouter);

const PORT = 5001;
app.listen(PORT, () => console.log("Backend running on", PORT));

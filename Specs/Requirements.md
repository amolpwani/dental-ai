# Requirements (System Spec)
**Owner:** User
**Last Updated:** 2025-12-03 14:00:00

## 1. Overview
Dental AI MVP - A web application for dental clinics to upload patient X-ray images and receive AI-powered analysis for tooth conditions including caries, calculus, gingivitis, mouth ulcers, tooth discoloration, and hypodontia.

## 2. Functional Requirements
- REQ-1.0: Professional UI for patient appointment creation
  - RATIONALE: Improve user experience and trust for dental clinic staff
  - ACCEPTANCE: Modern, clean interface with proper form validation and image preview

- REQ-2.0: Image upload with drag-and-drop and preview capability
  - RATIONALE: Users need visual confirmation of uploaded images
  - ACCEPTANCE: Thumbnails display before submission, drag-and-drop support

- REQ-3.0: AI results display in readable card format
  - RATIONALE: Dental staff need clear presentation of findings
  - ACCEPTANCE: Card-based layout with confidence scores, severity indicators, and condition icons

- REQ-4.0: Patient information management
  - RATIONALE: Track patient appointments and results
  - ACCEPTANCE: Store patient name, email, notes with appointment

- REQ-5.0: Patient-friendly AI recommendations
  - RATIONALE: Patients need clear guidance, not just technical probabilities
  - ACCEPTANCE: Display urgency level (Immediate/Soon/Routine/Healthy)
  - ACCEPTANCE: Show clear recommendation text and "Book Appointment" CTA
  - ACCEPTANCE: Compact probability bars for detailed breakdown
  - ACCEPTANCE: Patient-friendly condition descriptions

- REQ-6.0: Advanced multi-model dental analysis
  - RATIONALE: Provide detailed tooth-level analysis and detect doctor's markings
  - ACCEPTANCE: Detect circles/ROI marked by doctors on X-rays (red, blue, green, yellow)
  - ACCEPTANCE: Individual tooth detection with FDI numbering
  - ACCEPTANCE: Per-region condition analysis for marked areas
  - ACCEPTANCE: Enhanced API with full_analysis, roi_analysis, tooth_detection
  - ACCEPTANCE: Frontend displays marked regions and per-tooth findings

## 3. Non-Functional Requirements
- NFR-1.0: Responsive design for desktop and tablet
- NFR-2.0: Load time under 3 seconds
- NFR-3.0: Professional medical/dental aesthetic (teal color scheme)

## 4. Interfaces / APIs
- IF-1.0: POST /api/appointments (multipart form data)
  **Inputs:** patientName, patientEmail, notes, images[]
  **Outputs:** { id: string }
  **Errors:** 400 Bad Request, 500 Internal Server Error

- IF-2.0: GET /api/appointments/:id
  **Inputs:** appointment ID (path parameter)
  **Outputs:** Appointment object with images and AI results
  **Errors:** 404 Not Found

- IF-3.0: POST /analyze (dental-ai-service)
  **Inputs:** image file (multipart)
  **Outputs:** { probabilities: [{ condition, probability }], heatmapRegions: [] }

## 5. Data & Schemas
- SCH-1.0: Appointment
  - id: string
  - patientName: string
  - patientEmail: string
  - notes: string (optional)
  - images: AppointmentImage[]
  - createdAt: string (ISO date)

- SCH-2.0: AppointmentImage
  - id: string
  - url: string
  - path: string
  - aiResult: AIResult

- SCH-3.0: AIResult
  - imageId: string
  - probabilities: Probability[]
  - heatmapRegions: array

- SCH-4.0: Probability
  - condition: string (Calculus|Caries|Gingivitis|Mouth Ulcer|Tooth Discoloration|hypodontia)
  - probability: number (0-1)

## 6. Dependencies & Constraints
- Frontend: Next.js 14, React 18, TypeScript
- Backend: Node.js, Express
- AI Service: Python, FastAPI, PyTorch, Transformers
- Port Configuration: Frontend 3000, Backend 5001, AI Service 8000

## 7. Test Strategy
- Manual UI testing for responsiveness
- Form validation testing
- API endpoint testing
- AI model inference testing

## 8. Open Questions
- None currently


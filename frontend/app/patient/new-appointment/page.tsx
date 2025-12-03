"use client";

import { useState, useRef, useCallback } from "react";
import Link from "next/link";

interface ImagePreview {
  file: File;
  url: string;
  id: string;
}

export default function NewAppointmentPage() {
  const [images, setImages] = useState<ImagePreview[]>([]);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [appointmentId, setAppointmentId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isDragOver, setIsDragOver] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleFiles = useCallback((files: FileList | null) => {
    if (!files) return;
    
    const newImages: ImagePreview[] = [];
    Array.from(files).forEach((file) => {
      if (file.type.startsWith("image/")) {
        newImages.push({
          file,
          url: URL.createObjectURL(file),
          id: Math.random().toString(36).substring(7),
        });
      }
    });
    
    setImages((prev) => [...prev, ...newImages]);
  }, []);

  const handleDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      setIsDragOver(false);
      handleFiles(e.dataTransfer.files);
    },
    [handleFiles]
  );

  const handleDragOver = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setIsDragOver(true);
  }, []);

  const handleDragLeave = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setIsDragOver(false);
  }, []);

  const removeImage = useCallback((id: string) => {
    setImages((prev) => {
      const img = prev.find((i) => i.id === id);
      if (img) URL.revokeObjectURL(img.url);
      return prev.filter((i) => i.id !== id);
    });
  }, []);

  const handleSubmit = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    setIsSubmitting(true);
    setError(null);

    const formData = new FormData(e.currentTarget);
    
    // Remove the file input data and add our managed images
    formData.delete("images");
    images.forEach((img) => {
      formData.append("images", img.file);
    });

    try {
      const res = await fetch("http://localhost:5001/api/appointments", {
        method: "POST",
        body: formData,
      });

      if (!res.ok) {
        throw new Error("Failed to create appointment");
      }

      const data = await res.json();
      setAppointmentId(data.id);
      
      // Clean up image URLs
      images.forEach((img) => URL.revokeObjectURL(img.url));
      setImages([]);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong");
    } finally {
      setIsSubmitting(false);
    }
  };

  if (appointmentId) {
    return (
      <div>
        <div className="alert alert-success">
          <span className="alert-icon">✅</span>
          <div>
            <strong>Appointment created successfully!</strong>
            <p style={{ marginTop: "0.25rem", opacity: 0.9 }}>
              The X-ray images are being analyzed by our AI system.
            </p>
          </div>
        </div>
        
        <div className="card">
          <div className="card-body" style={{ textAlign: "center", padding: "3rem" }}>
            <div style={{ fontSize: "4rem", marginBottom: "1.5rem" }}>🎉</div>
            <h2 style={{ marginBottom: "1rem" }}>Analysis Complete</h2>
            <p style={{ color: "var(--gray-500)", marginBottom: "2rem" }}>
              Your appointment has been created and the dental X-rays have been analyzed.
            </p>
            <div style={{ display: "flex", gap: "1rem", justifyContent: "center" }}>
              <Link href={`/appointments/${appointmentId}`} className="btn btn-primary btn-lg">
                <span>📊</span> View Results
              </Link>
              <button
                onClick={() => {
                  setAppointmentId(null);
                  setError(null);
                }}
                className="btn btn-secondary btn-lg"
              >
                <span>➕</span> New Appointment
              </button>
            </div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div>
      <div className="page-header">
        <h1 className="page-title">New Appointment</h1>
        <p className="page-subtitle">
          Enter patient details and upload dental X-ray images for AI analysis
        </p>
      </div>

      {error && (
        <div className="alert alert-error">
          <span className="alert-icon">⚠️</span>
          <div>
            <strong>Error</strong>
            <p>{error}</p>
          </div>
        </div>
      )}

      <form onSubmit={handleSubmit}>
        <div className="grid-2">
          {/* Patient Information */}
          <div className="card">
            <div className="card-header">
              <h3 className="card-title">
                <span>👤</span> Patient Information
              </h3>
            </div>
            <div className="card-body">
              <div className="form-group">
                <label className="form-label">
                  Patient Name <span className="required">*</span>
                </label>
                <input
                  type="text"
                  name="patientName"
                  className="form-input"
                  placeholder="Enter patient's full name"
                  required
                />
              </div>

              <div className="form-group">
                <label className="form-label">
                  Email Address <span className="required">*</span>
                </label>
                <input
                  type="email"
                  name="patientEmail"
                  className="form-input"
                  placeholder="patient@example.com"
                  required
                />
                <p className="form-hint">
                  Results will be sent to this email address
                </p>
              </div>

              <div className="form-group" style={{ marginBottom: 0 }}>
                <label className="form-label">Clinical Notes</label>
                <textarea
                  name="notes"
                  className="form-textarea"
                  placeholder="Enter any relevant clinical observations, symptoms, or notes..."
                />
              </div>
            </div>
          </div>

          {/* Image Upload */}
          <div className="card">
            <div className="card-header">
              <h3 className="card-title">
                <span>📷</span> X-Ray Images
              </h3>
            </div>
            <div className="card-body">
              <div
                className={`upload-zone ${isDragOver ? "drag-over" : ""}`}
                onDrop={handleDrop}
                onDragOver={handleDragOver}
                onDragLeave={handleDragLeave}
                onClick={() => fileInputRef.current?.click()}
              >
                <div className="upload-icon">🦷</div>
                <div className="upload-title">
                  Drop X-ray images here
                </div>
                <div className="upload-subtitle">
                  or <strong>click to browse</strong> from your computer
                </div>
                <input
                  ref={fileInputRef}
                  type="file"
                  name="images"
                  accept="image/*"
                  multiple
                  onChange={(e) => handleFiles(e.target.files)}
                  style={{ display: "none" }}
                />
              </div>

              {images.length > 0 && (
                <div className="preview-grid">
                  {images.map((img) => (
                    <div key={img.id} className="preview-item">
                      <img src={img.url} alt="Preview" />
                      <button
                        type="button"
                        className="preview-remove"
                        onClick={() => removeImage(img.id)}
                        title="Remove image"
                      >
                        ×
                      </button>
                    </div>
                  ))}
                </div>
              )}

              {images.length > 0 && (
                <p className="form-hint" style={{ marginTop: "1rem" }}>
                  {images.length} image{images.length !== 1 ? "s" : ""} selected
                </p>
              )}
            </div>
          </div>
        </div>

        {/* Submit Button */}
        <div style={{ marginTop: "2rem", textAlign: "center" }}>
          <button
            type="submit"
            className="btn btn-primary btn-lg"
            disabled={isSubmitting || images.length === 0}
          >
            {isSubmitting ? (
              <>
                <span className="spinner"></span>
                Analyzing Images...
              </>
            ) : (
              <>
                <span>🔬</span>
                Submit for Analysis
              </>
            )}
          </button>
          {images.length === 0 && (
            <p className="form-hint" style={{ marginTop: "0.75rem" }}>
              Please upload at least one X-ray image
            </p>
          )}
        </div>
      </form>
    </div>
  );
}

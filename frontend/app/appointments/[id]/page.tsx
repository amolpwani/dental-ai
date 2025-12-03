import Link from "next/link";

interface Probability {
  condition: string;
  probability: number;
}

interface ROIRegion {
  type: string;
  color?: string;
  bbox: number[];
  analysis?: {
    predictions: Probability[];
    top_condition: string;
    top_probability: number;
  };
}

interface ROIAnalysis {
  has_markings: boolean;
  total_detected: number;
  analyzed_regions: ROIRegion[];
}

interface ToothInfo {
  number: number;
  name: string;
  type: string;
  quadrant: string;
  is_wisdom_tooth: boolean;
}

interface DetectedTooth {
  type: string;
  bbox: number[];
  confidence: number;
  tooth_number: number;
  tooth_info?: ToothInfo;
}

interface ToothDetection {
  teeth_detected: number;
  detection_method: string;
  teeth: DetectedTooth[];
}

interface Recommendation {
  urgency: string;
  title: string;
  message: string;
  action: string;
  has_marked_regions: boolean;
}

interface AIResult {
  imageId: string;
  probabilities: Probability[];
  roiAnalysis?: ROIAnalysis;
  toothDetection?: ToothDetection;
  recommendation?: Recommendation;
}

interface AppointmentImage {
  id: string;
  url: string;
  aiResult: AIResult | null;
}

interface Appointment {
  id: string;
  patientName: string;
  patientEmail: string;
  notes?: string;
  images: AppointmentImage[];
  createdAt?: string;
}

// Condition descriptions for patients
const conditionInfo: Record<string, { description: string; severity: 'high' | 'medium' | 'low' }> = {
  caries: {
    description: "Tooth decay (cavity) detected. This can worsen if left untreated and may cause pain or infection.",
    severity: 'high'
  },
  calculus: {
    description: "Tartar buildup found. Professional cleaning recommended to prevent gum disease.",
    severity: 'medium'
  },
  gingivitis: {
    description: "Gum inflammation detected. Early treatment can prevent progression to serious gum disease.",
    severity: 'medium'
  },
  "mouth ulcer": {
    description: "Mouth sore identified. Usually heals on its own, but persistent ulcers should be examined.",
    severity: 'low'
  },
  "tooth discoloration": {
    description: "Tooth staining or discoloration noted. May be cosmetic or indicate underlying issues.",
    severity: 'low'
  },
  hypodontia: {
    description: "Missing tooth development detected. Consultation recommended for treatment options.",
    severity: 'medium'
  }
};

type UrgencyLevel = 'urgent' | 'soon' | 'routine' | 'healthy';

interface RecommendationDisplay {
  level: UrgencyLevel;
  icon: string;
  badge: string;
  title: string;
  message: string;
  buttonText: string;
}

function getRecommendation(topCondition: string | null, topProbability: number, hasMarkedRegions: boolean = false): RecommendationDisplay {
  const condition = topCondition?.toLowerCase() || '';
  
  // Boost urgency if doctor marked specific regions
  const markedBoost = hasMarkedRegions ? 0.1 : 0;
  const adjustedProb = Math.min(1, topProbability + markedBoost);
  
  if (adjustedProb >= 0.7 && (condition.includes('caries') || condition.includes('gingivitis'))) {
    return {
      level: 'urgent',
      icon: '🚨',
      badge: 'Immediate Attention',
      title: 'We Recommend Booking an Appointment Soon',
      message: `Our AI has detected signs of ${condition === 'caries' ? 'tooth decay (cavity)' : 'gum inflammation'} with high confidence. Early treatment is important to prevent further damage and discomfort.`,
      buttonText: 'Book Appointment Now'
    };
  }
  
  if (adjustedProb >= 0.5 || (adjustedProb >= 0.3 && (condition.includes('caries') || condition.includes('gingivitis')))) {
    return {
      level: 'soon',
      icon: '⚠️',
      badge: 'Schedule Soon',
      title: 'A Dental Checkup is Recommended',
      message: 'Our analysis suggests some areas that should be examined by a dentist. Scheduling an appointment within the next few weeks would be beneficial.',
      buttonText: 'Schedule Checkup'
    };
  }
  
  if (adjustedProb >= 0.1) {
    return {
      level: 'routine',
      icon: '📋',
      badge: 'Routine Care',
      title: 'Continue Regular Dental Care',
      message: 'No major concerns detected, but regular dental checkups are important for maintaining oral health.',
      buttonText: 'Schedule Routine Visit'
    };
  }
  
  return {
    level: 'healthy',
    icon: '✨',
    badge: 'Looking Good',
    title: 'Your Teeth Look Healthy!',
    message: 'Great news! Our AI analysis didn\'t detect any significant concerns. Keep up with your regular brushing, flossing, and routine dental visits.',
    buttonText: 'Schedule Next Checkup'
  };
}

function formatConditionName(condition: string): string {
  return condition
    .replace(/_/g, " ")
    .split(' ')
    .map(word => word.charAt(0).toUpperCase() + word.slice(1).toLowerCase())
    .join(' ');
}

function getBarClass(probability: number): string {
  if (probability >= 0.5) return 'high';
  if (probability >= 0.2) return 'medium';
  return 'low';
}

export default async function AppointmentPage({
  params,
}: {
  params: { id: string };
}) {
  const res = await fetch(
    `http://localhost:5001/api/appointments/${params.id}`,
    { cache: "no-store" }
  );

  if (!res.ok) {
    return (
      <div className="card">
        <div className="card-body" style={{ textAlign: "center", padding: "3rem" }}>
          <div style={{ fontSize: "4rem", marginBottom: "1.5rem" }}>😕</div>
          <h2 style={{ marginBottom: "1rem" }}>Appointment Not Found</h2>
          <p style={{ color: "var(--gray-500)", marginBottom: "2rem" }}>
            The appointment you&apos;re looking for doesn&apos;t exist or has been removed.
          </p>
          <Link href="/patient/new-appointment" className="btn btn-primary">
            Create New Appointment
          </Link>
        </div>
      </div>
    );
  }

  const appointment: Appointment = await res.json();

  // Aggregate all probabilities and check for marked regions
  const allProbabilities: Probability[] = [];
  let hasMarkedRegions = false;
  let totalTeethDetected = 0;
  
  appointment.images.forEach(img => {
    if (img.aiResult?.probabilities) {
      allProbabilities.push(...img.aiResult.probabilities);
    }
    if (img.aiResult?.roiAnalysis?.has_markings) {
      hasMarkedRegions = true;
    }
    if (img.aiResult?.toothDetection?.teeth_detected) {
      totalTeethDetected += img.aiResult.toothDetection.teeth_detected;
    }
  });

  const sortedAll = [...allProbabilities].sort((a, b) => b.probability - a.probability);
  const topResult = sortedAll[0];
  const recommendation = getRecommendation(
    topResult?.condition || null, 
    topResult?.probability || 0,
    hasMarkedRegions
  );

  return (
    <div>
      {/* Patient Card */}
      <div className="patient-card">
        <div className="patient-header">
          <div className="patient-avatar">👤</div>
          <div>
            <h1 className="patient-name">{appointment.patientName}</h1>
            <p className="patient-email">{appointment.patientEmail}</p>
          </div>
        </div>
        <div className="patient-meta">
          <div className="meta-item">
            <span className="meta-label">Images Analyzed:</span>
            <span className="meta-value">{appointment.images.length}</span>
          </div>
          {hasMarkedRegions && (
            <div className="meta-item">
              <span className="meta-label">🔴 Doctor&apos;s Markings:</span>
              <span className="meta-value">Detected</span>
            </div>
          )}
          <div className="meta-item">
            <span className="meta-label">Appointment ID:</span>
            <span className="meta-value">{appointment.id}</span>
          </div>
        </div>
      </div>

      {/* Recommendation Card */}
      <div className={`recommendation-card ${recommendation.level}`}>
        <div className="recommendation-header">
          <div className="recommendation-icon">{recommendation.icon}</div>
          <div className="recommendation-content">
            <div className="recommendation-urgency">
              {recommendation.badge}
            </div>
            <h2 className="recommendation-title">{recommendation.title}</h2>
            <p className="recommendation-text">{recommendation.message}</p>
            {hasMarkedRegions && (
              <p className="recommendation-text" style={{ marginTop: '0.5rem', fontStyle: 'italic' }}>
                📍 Your dentist has marked specific areas of concern on the X-ray.
              </p>
            )}
          </div>
        </div>
        <div className="recommendation-actions">
          <button className={`btn btn-lg btn-${recommendation.level}`}>
            📅 {recommendation.buttonText}
          </button>
          <Link href="/patient/new-appointment" className="btn btn-secondary btn-lg">
            Upload More Images
          </Link>
        </div>
      </div>

      {/* Analysis Details */}
      <div className="page-header">
        <h2 className="page-title">Detailed Analysis</h2>
        <p className="page-subtitle">
          Breakdown of findings from {appointment.images.length} X-ray image{appointment.images.length !== 1 ? 's' : ''}
        </p>
      </div>

      {/* Results Grid */}
      <div className="results-grid">
        {appointment.images.map((image, index) => {
          const probabilities = image.aiResult?.probabilities || [];
          const sortedProbs = [...probabilities].sort((a, b) => b.probability - a.probability);
          const primaryFinding = sortedProbs[0];
          const conditionKey = primaryFinding?.condition?.toLowerCase() || '';
          const conditionDetails = conditionInfo[conditionKey];
          
          const roiAnalysis = image.aiResult?.roiAnalysis;
          const toothDetection = image.aiResult?.toothDetection;

          return (
            <div key={image.id} className="result-card">
              <div className="result-image">
                <img
                  src={`http://localhost:5001${image.url}`}
                  alt={`Dental X-ray ${index + 1}`}
                />
                {roiAnalysis?.has_markings && (
                  <div style={{
                    position: 'absolute',
                    top: '10px',
                    left: '10px',
                    background: 'rgba(239, 68, 68, 0.9)',
                    color: 'white',
                    padding: '4px 10px',
                    borderRadius: '12px',
                    fontSize: '0.75rem',
                    fontWeight: '600'
                  }}>
                    🔴 {roiAnalysis.total_detected} Marked Region{roiAnalysis.total_detected !== 1 ? 's' : ''}
                  </div>
                )}
              </div>
              <div className="result-content">
                <div className="result-header">
                  <span className="result-title">X-Ray #{index + 1}</span>
                </div>

                {/* Primary Finding */}
                {primaryFinding && primaryFinding.probability >= 0.1 && (
                  <div className="primary-finding">
                    <div className="primary-finding-header">
                      <span className="primary-finding-label">
                        {formatConditionName(primaryFinding.condition)}
                      </span>
                      <span className={`primary-finding-badge ${primaryFinding.probability >= 0.5 ? 'detected' : ''}`}>
                        {(primaryFinding.probability * 100).toFixed(0)}%
                      </span>
                    </div>
                    {conditionDetails && (
                      <p className="primary-finding-desc">{conditionDetails.description}</p>
                    )}
                  </div>
                )}

                {/* Marked Regions Analysis */}
                {roiAnalysis?.has_markings && roiAnalysis.analyzed_regions?.length > 0 && (
                  <>
                    <div className="section-divider">📍 Marked Regions</div>
                    <div style={{ marginBottom: '1rem' }}>
                      {roiAnalysis.analyzed_regions.map((region, idx) => (
                        <div key={idx} style={{
                          background: 'var(--gray-50)',
                          borderRadius: 'var(--radius)',
                          padding: '0.75rem 1rem',
                          marginBottom: '0.5rem',
                          borderLeft: `3px solid ${region.color === 'red' ? '#ef4444' : region.color === 'blue' ? '#3b82f6' : '#10b981'}`
                        }}>
                          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                            <span style={{ fontWeight: '600', fontSize: '0.9rem' }}>
                              {region.color ? `${region.color.charAt(0).toUpperCase() + region.color.slice(1)} ` : ''}
                              {region.type === 'circle' ? 'Circle' : region.type === 'colored_marking' ? 'Marking' : 'Region'}
                            </span>
                            {region.analysis && (
                              <span style={{ 
                                fontSize: '0.8rem', 
                                color: region.analysis.top_probability >= 0.5 ? '#dc2626' : 'var(--gray-600)'
                              }}>
                                {formatConditionName(region.analysis.top_condition)}: {(region.analysis.top_probability * 100).toFixed(0)}%
                              </span>
                            )}
                          </div>
                        </div>
                      ))}
                    </div>
                  </>
                )}

                {/* Tooth Detection Info */}
                {toothDetection && toothDetection.teeth_detected > 0 && (
                  <>
                    <div className="section-divider">🦷 Teeth Detected</div>
                    <div style={{ 
                      background: 'var(--primary-50)', 
                      borderRadius: 'var(--radius)',
                      padding: '0.75rem 1rem',
                      marginBottom: '1rem'
                    }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                        <span style={{ fontWeight: '600', color: 'var(--primary-700)' }}>
                          {toothDetection.teeth_detected} teeth identified
                        </span>
                        <span style={{ fontSize: '0.8rem', color: 'var(--gray-500)' }}>
                          via {toothDetection.detection_method}
                        </span>
                      </div>
                      {toothDetection.teeth.slice(0, 3).map((tooth, idx) => (
                        tooth.tooth_info && (
                          <div key={idx} style={{ 
                            fontSize: '0.85rem', 
                            color: 'var(--gray-600)',
                            marginTop: '0.25rem'
                          }}>
                            • {tooth.tooth_info.name}
                            {tooth.tooth_info.is_wisdom_tooth && ' ⚠️'}
                          </div>
                        )
                      ))}
                      {toothDetection.teeth.length > 3 && (
                        <div style={{ fontSize: '0.8rem', color: 'var(--gray-400)', marginTop: '0.25rem' }}>
                          +{toothDetection.teeth.length - 3} more teeth
                        </div>
                      )}
                    </div>
                  </>
                )}

                <div className="section-divider">All Conditions</div>

                {sortedProbs.length > 0 ? (
                  <div className="findings-compact">
                    {sortedProbs.map((prob, idx) => (
                      <div key={idx} className="finding-compact">
                        <span className="finding-compact-label">
                          {formatConditionName(prob.condition)}
                        </span>
                        <div className="finding-compact-bar">
                          <div 
                            className={`finding-compact-fill ${getBarClass(prob.probability)}`}
                            style={{ width: `${Math.max(prob.probability * 100, 2)}%` }}
                          />
                        </div>
                        <span className="finding-compact-value">
                          {(prob.probability * 100).toFixed(0)}%
                        </span>
        </div>
      ))}
                  </div>
                ) : (
                  <div style={{ 
                    textAlign: "center", 
                    padding: "2rem",
                    color: "var(--gray-500)" 
                  }}>
                    <div style={{ fontSize: "2rem", marginBottom: "0.5rem" }}>🔍</div>
                    <p>No analysis results available</p>
                  </div>
                )}
              </div>
            </div>
          );
        })}
      </div>

      {/* Bottom Actions */}
      <div style={{ marginTop: "2rem", display: "flex", gap: "1rem", justifyContent: "center" }}>
        <Link href="/" className="btn btn-secondary">
          <span>🏠</span> Back to Dashboard
        </Link>
      </div>
    </div>
  );
}

import Link from "next/link";

export default function HomePage() {
  return (
    <div>
      <section className="hero">
        <div className="hero-icon">🦷✨</div>
        <h1 className="hero-title">Smart Dental Analysis</h1>
        <p className="hero-subtitle">
          Upload dental X-rays and receive instant AI-powered analysis. 
          Detect cavities, assess tooth health, and streamline your diagnostic workflow.
        </p>
        <Link href="/patient/new-appointment" className="btn btn-primary btn-lg">
          <span>📋</span> Create New Appointment
        </Link>
      </section>

      <section className="feature-grid">
        <div className="feature-card">
          <div className="feature-icon">🔬</div>
          <h3 className="feature-title">AI-Powered Analysis</h3>
          <p className="feature-desc">
            Advanced machine learning models analyze dental X-rays to detect 
            potential issues with high accuracy.
          </p>
        </div>

        <div className="feature-card">
          <div className="feature-icon">⚡</div>
          <h3 className="feature-title">Instant Results</h3>
          <p className="feature-desc">
            Get comprehensive analysis results in seconds, not hours. 
            Speed up your diagnostic process.
          </p>
        </div>

        <div className="feature-card">
          <div className="feature-icon">📊</div>
          <h3 className="feature-title">Detailed Reports</h3>
          <p className="feature-desc">
            Receive detailed findings with confidence scores and 
            actionable insights for each image.
          </p>
        </div>

        <div className="feature-card">
          <div className="feature-icon">🔒</div>
          <h3 className="feature-title">Secure & Private</h3>
          <p className="feature-desc">
            Patient data is handled with care. All images are processed 
            securely and confidentially.
          </p>
        </div>
      </section>
    </div>
  );
}


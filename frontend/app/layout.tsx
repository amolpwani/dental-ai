import "./globals.css";
import Link from "next/link";

export const metadata = {
  title: "DentalAI Pro - Smart Dental Analysis",
  description: "AI-powered dental X-ray analysis for modern dental practices",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body>
        <header className="header">
          <div className="header-content">
            <Link href="/" className="logo">
              <div className="logo-icon">🦷</div>
              <div className="logo-text">
                DentalAI <span>Pro</span>
              </div>
            </Link>
            <nav className="nav">
              <Link href="/" className="nav-link">
                Dashboard
              </Link>
              <Link href="/patient/new-appointment" className="nav-link">
                New Appointment
              </Link>
            </nav>
          </div>
        </header>
        <main className="main">{children}</main>
      </body>
    </html>
  );
}

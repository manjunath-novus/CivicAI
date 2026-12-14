import {
  ArrowRight,
  Bot,
  ClipboardList,
  MapPin,
  ShieldCheck,
  Search,
  CheckCircle2,
  Building2,
  Droplets,
  Lightbulb,
  Trash2,
  Construction,
  Waves,
  Sparkles,
  CircleHelp,
} from 'lucide-react'

import { Link } from 'react-router-dom'

const features = [
  {
    icon: ClipboardList,
    title: 'Easy Complaint Registration',
    description:
      'Report municipal issues through a simple, structured complaint form.',
  },
  {
    icon: Bot,
    title: 'AI-Powered Assistant',
    description:
      'Register and track grievances using our conversational assistant.',
  },
  {
    icon: Search,
    title: 'Transparent Tracking',
    description:
      'Follow the progress of your complaint using its unique reference number.',
  },
  {
    icon: ShieldCheck,
    title: 'Secure Access',
    description:
      'Dedicated role-based access for citizens, municipal officers and administrators.',
  },
]

const categories = [
  { icon: Construction, name: 'Roads & Potholes' },
  { icon: Trash2, name: 'Garbage & Waste' },
  { icon: Lightbulb, name: 'Streetlights' },
  { icon: Droplets, name: 'Water Supply' },
  { icon: Waves, name: 'Drainage' },
  { icon: Sparkles, name: 'Sanitation' },
  { icon: Building2, name: 'Public Property' },
  { icon: CircleHelp, name: 'Other Issues' },
]

const steps = [
  {
    number: '01',
    title: 'Report an issue',
    description:
      'Describe the civic problem and provide its location.',
  },
  {
    number: '02',
    title: 'Department assignment',
    description:
      'Your complaint is directed to the appropriate department.',
  },
  {
    number: '03',
    title: 'Track progress',
    description:
      'Follow status updates throughout the resolution process.',
  },
]

export default function HomePage() {
  return (
    <>
      <section className="hero">
        <div className="container hero-grid">
          <div className="hero-content">
            <span className="eyebrow">
              <Sparkles size={16} />
              INTELLIGENT CIVIC SERVICES
            </span>

            <h1>
                 Better cities begin with{' '}
                 <span>your voice.</span>
            </h1>

            <p className="hero-description">
              Report civic problems, connect with municipal
              departments and track your grievances through
              one intelligent platform.
            </p>

            <div className="hero-actions">
              <Link
                to="/register"
                className="button button-primary"
              >
                Report a Complaint
                <ArrowRight size={18} />
              </Link>

              <Link
                to="/chatbot"
                className="button button-outline"
              >
                <Bot size={19} />
                AI Assistant
              </Link>
            </div>

            <div className="hero-trust">
              <span>
                <ShieldCheck size={16} />
                Secure access
              </span>

              <span>
                <CheckCircle2 size={16} />
                Transparent workflow
              </span>
            </div>
          </div>

          <div className="hero-visual">
            <div className="demo-card">
              <div className="demo-header">
                <span>Complaint overview</span>
                <span className="demo-label">
                  Example
                </span>
              </div>

              <div className="demo-complaint">
                <div className="demo-icon">
                  <Construction size={26} />
                </div>

                <div>
                  <strong>Damaged road surface</strong>
                  <p>
                    <MapPin size={14} />
                    Example Main Road
                  </p>
                </div>
              </div>

              <div className="demo-reference">
                Reference
                <strong>CIV-2026-EXAMPLE</strong>
              </div>

              <div className="demo-timeline">
                <div className="timeline-item complete">
                  <CheckCircle2 size={20} />
                  <div>
                    <strong>Complaint registered</strong>
                    <small>Request received</small>
                  </div>
                </div>

                <div className="timeline-item complete">
                  <CheckCircle2 size={20} />
                  <div>
                    <strong>Department assigned</strong>
                    <small>Road Maintenance</small>
                  </div>
                </div>

                <div className="timeline-item current">
                  <span className="timeline-dot" />
                  <div>
                    <strong>In progress</strong>
                    <small>Awaiting resolution</small>
                  </div>
                </div>
              </div>
            </div>

            <div className="floating-card">
              <Bot size={26} />
              <div>
                <strong>Intelligent Assistance</strong>
                <small>Guided complaint registration</small>
              </div>
            </div>
          </div>
        </div>
      </section>

      <section className="section container">
        <div className="section-heading">
          <span className="eyebrow">PLATFORM FEATURES</span>
          <h2>Municipal services, simplified.</h2>
          <p>
            Everything you need to manage your civic
            grievances in one place.
          </p>
        </div>

        <div className="feature-grid">
          {features.map(({ icon: Icon, title, description }) => (
            <article className="feature-card" key={title}>
              <div className="feature-icon">
                <Icon size={25} />
              </div>
              <h3>{title}</h3>
              <p>{description}</p>
            </article>
          ))}
        </div>
      </section>

      <section className="section section-muted">
        <div className="container">
          <div className="section-heading">
            <span className="eyebrow">CIVIC ISSUES</span>
            <h2>What can you report?</h2>
            <p>
              Eight categories of municipal grievances.
            </p>
          </div>

          <div className="category-grid">
            {categories.map(({ icon: Icon, name }) => (
              <div className="category-card" key={name}>
                <Icon size={29} />
                <strong>{name}</strong>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section className="section container">
        <div className="section-heading">
          <span className="eyebrow">HOW IT WORKS</span>
          <h2>Three simple steps.</h2>
        </div>

        <div className="steps-grid">
          {steps.map((step) => (
            <article className="step-card" key={step.number}>
              <span className="step-number">
                {step.number}
              </span>

              <h3>{step.title}</h3>
              <p>{step.description}</p>
            </article>
          ))}
        </div>
      </section>

      <section className="container cta-section">
        <div className="cta-card">
          <div>
            <h2>Make your community better.</h2>
            <p>
              Start by reporting a civic issue today.
            </p>
          </div>

          <Link
            to="/register"
            className="button button-white"
          >
            Create an Account
            <ArrowRight size={18} />
          </Link>
        </div>
      </section>
    </>
  )
}
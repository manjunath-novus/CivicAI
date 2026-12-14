import { Construction, ArrowLeft } from 'lucide-react'
import { Link } from 'react-router-dom'

interface PlaceholderPageProps {
  title: string
  description: string
}

export default function PlaceholderPage({
  title,
  description,
}: PlaceholderPageProps) {
  return (
    <section className="placeholder-page container">
      <div className="placeholder-card">
        <div className="feature-icon">
          <Construction size={30} />
        </div>

        <h1>{title}</h1>

        <p>{description}</p>

        <p className="muted-text">
          This module will be enabled in the upcoming
          frontend integration step.
        </p>

        <Link to="/" className="button button-primary">
          <ArrowLeft size={18} />
          Back to Home
        </Link>
      </div>
    </section>
  )
}
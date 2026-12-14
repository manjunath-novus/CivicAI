import { Link } from 'react-router-dom'
import { ArrowLeft } from 'lucide-react'

export default function NotFoundPage() {
  return (
    <section className="placeholder-page container">
      <div className="placeholder-card">
        <span className="error-number">404</span>

        <h1>Page not found</h1>

        <p>
          The page you requested does not exist.
        </p>

        <Link to="/" className="button button-primary">
          <ArrowLeft size={18} />
          Return Home
        </Link>
      </div>
    </section>
  )
}
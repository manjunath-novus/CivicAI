import { Link } from 'react-router-dom'

import {
  ClipboardList,
  Bot,
  ShieldCheck,
  UserRound,
} from 'lucide-react'

import { useAuth } from '../hooks/useAuth'

export default function DashboardPage() {
  const { user } = useAuth()

  if (!user) return null

  const roleNames = {
    citizen: 'Citizen',
    admin: 'Administrator',
    officer: 'Municipal Officer',
  }

  return (
    <section className="container dashboard-page">
      <span className="eyebrow">
        <ShieldCheck size={16} />
        AUTHENTICATED WORKSPACE
      </span>

      <h1>Welcome, {user.name}</h1>

      <p className="muted-text">
        {roleNames[user.role]} Dashboard
      </p>

      <div className="dashboard-profile">
        <div className="feature-icon">
          <UserRound size={25} />
        </div>

        <div>
          <h3>{user.name}</h3>
          <p>{user.email}</p>
          <p>{roleNames[user.role]}</p>
        </div>
      </div>

      {user.role === 'citizen' ? (
        <div className="dashboard-links">
          <Link
            className="feature-card"
            to="/complaints"
          >
            <div className="feature-icon">
              <ClipboardList size={25} />
            </div>

            <h3>My Complaints</h3>

            <p>
              Register, manage and track your grievances.
            </p>
          </Link>

          <Link
            className="feature-card"
            to="/chatbot"
          >
            <div className="feature-icon">
              <Bot size={25} />
            </div>

            <h3>AI Assistant</h3>

            <p>
              Get conversational assistance with complaints.
            </p>
          </Link>
        </div>
      ) : (
        <div className="feature-card">
          <h3>{roleNames[user.role]} Workspace</h3>

          <p>
            Your account is authenticated.
            Management tools will be added in Phase 7.
          </p>
        </div>
      )}
    </section>
  )
}
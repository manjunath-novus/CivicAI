import { useEffect, useState } from 'react'

import { Link } from 'react-router-dom'

import {
  ClipboardList,
  Bot,
  Clock,
  CheckCircle,
  Plus,
  ShieldCheck,
} from 'lucide-react'

import { useAuth } from '../hooks/useAuth'

import ComplaintCard from '../components/ComplaintCard'

import {
  complaintService,
} from '../services/complaintService'

import type {
  ComplaintSummary,
} from '../types/complaint'

interface DashboardStats {
  total: number
  pending: number
  active: number
  resolved: number
}

function CitizenDashboard() {
  const [stats, setStats] =
    useState<DashboardStats | null>(null)

  const [recent, setRecent] =
    useState<ComplaintSummary[]>([])

  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [reloadKey, setReloadKey] = useState(0)

  useEffect(() => {
    const controller = new AbortController()
    const signal = controller.signal

    async function loadDashboard() {
      setLoading(true)
      setError('')

      try {
        const [
          all,
          pending,
          assigned,
          inProgress,
          resolved,
        ] = await Promise.all([
          complaintService.list({ limit: 3 }, signal),

          complaintService.list(
            { status: 'pending', limit: 1 },
            signal,
          ),

          complaintService.list(
            { status: 'assigned', limit: 1 },
            signal,
          ),

          complaintService.list(
            { status: 'in_progress', limit: 1 },
            signal,
          ),

          complaintService.list(
            { status: 'resolved', limit: 1 },
            signal,
          ),
        ])

        if (!signal.aborted) {
          setStats({
            total: all.total,
            pending: pending.total,
            active: assigned.total + inProgress.total,
            resolved: resolved.total,
          })

          setRecent(all.items)
        }
      } catch (err) {
        if (!signal.aborted) {
          setError(
            err instanceof Error
              ? err.message
              : 'Unable to load dashboard.',
          )
        }
      } finally {
        if (!signal.aborted) {
          setLoading(false)
        }
      }
    }

    void loadDashboard()

    return () => controller.abort()
  }, [reloadKey])

  const cards = stats
    ? [
        {
          title: 'Total Complaints',
          value: stats.total,
          icon: ClipboardList,
          color: 'teal',
        },
        {
          title: 'Pending',
          value: stats.pending,
          icon: Clock,
          color: 'amber',
        },
        {
          title: 'Assigned / In Progress',
          value: stats.active,
          icon: Clock,
          color: 'blue',
        },
        {
          title: 'Resolved',
          value: stats.resolved,
          icon: CheckCircle,
          color: 'green',
        },
      ]
    : []

  return (
    <>
      <div className="dashboard-links">
        <Link
          className="feature-card"
          to="/complaints/new"
        >
          <div className="feature-icon">
            <Plus size={25} />
          </div>

          <h3>Register a Complaint</h3>
          <p>Report a new municipal issue.</p>
        </Link>

        <Link
          className="feature-card"
          to="/chatbot"
        >
          <div className="feature-icon">
            <Bot size={25} />
          </div>

          <h3>AI Assistant</h3>
          <p>Get conversational grievance assistance.</p>
        </Link>
      </div>

      {loading ? (
        <div className="page-state" role="status">
          Loading dashboard...
        </div>
      ) : error ? (
        <div className="page-state">
          <p role="alert">{error}</p>

          <button
            className="button button-primary"
            onClick={() => setReloadKey((key) => key + 1)}
          >
            Retry
          </button>
        </div>
      ) : (
        <>
          <div className="stats-grid">
            {cards.map((card) => (
              <article
                className="stat-card"
                key={card.title}
              >
                <div
                  className={`stat-icon stat-${card.color}`}
                >
                  <card.icon size={23} />
                </div>

                <p>{card.title}</p>

                <strong>{card.value}</strong>
              </article>
            ))}
          </div>

          <p className="muted-text">
            Total includes closed and rejected complaints.
          </p>

          <div className="page-heading recent-heading">
            <h2>Recent Complaints</h2>

            <Link
              to="/complaints"
              className="button button-outline"
            >
              View All
            </Link>
          </div>

          {recent.length === 0 ? (
            <div className="page-state">
              <ClipboardList size={40} />

              <h3>No complaints yet</h3>

              <p>
                Your registered complaints will appear here.
              </p>
            </div>
          ) : (
            <div className="complaint-grid">
              {recent.map((complaint) => (
                <ComplaintCard
                  complaint={complaint}
                  key={complaint.id}
                />
              ))}
            </div>
          )}
        </>
      )}
    </>
  )
}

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
        <div>
          <h3>{user.name}</h3>
          <p>{user.email}</p>
        </div>
      </div>

      {user.role === 'citizen' ? (
        <CitizenDashboard />
      ) : (
       <div className="feature-card">
  <h3>{roleNames[user.role]} Workspace</h3>

  {user.role === 'admin' ? (
    <>
      <p>
        Access municipal administration tools.
      </p>

      <Link
        to="/admin"
        className="button button-primary"
      >
        Open Admin Portal
      </Link>
    </>
  ) : (
    <>
      <p>
        Manage assigned municipal complaints
        and update resolution progress.
      </p>

      <Link
        to="/officer"
        className="button button-primary"
      >
        Open Officer Portal
      </Link>
    </>
  )}
</div>
      )}
    </section>
  )
}
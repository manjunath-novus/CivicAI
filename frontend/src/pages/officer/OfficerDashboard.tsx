import { useEffect, useState } from 'react'

import { Link } from 'react-router-dom'

import {
  Activity,
  ClipboardList,
  ArrowRight,
  ShieldCheck,
} from 'lucide-react'

import { useAuth } from '../../hooks/useAuth'

import {
  officerService,
} from '../../services/officerService'

import type {
  OfficerDashboardData,
} from '../../services/officerService'

function formatLabel(key: string): string {
  return key
    .split('_')
    .map(
      (word) =>
        word.charAt(0).toUpperCase() + word.slice(1),
    )
    .join(' ')
}

function extractMetrics(
  data: OfficerDashboardData,
  prefix = '',
): Array<{
  label: string
  value: number
}> {
  return Object.entries(data).flatMap(
    ([key, value]) => {
      const label = prefix
        ? `${prefix} ${formatLabel(key)}`
        : formatLabel(key)

      if (
        typeof value === 'number' &&
        Number.isFinite(value)
      ) {
        return [{ label, value }]
      }

      if (
        value &&
        typeof value === 'object' &&
        !Array.isArray(value)
      ) {
        return extractMetrics(
          value as OfficerDashboardData,
          label,
        )
      }

      return []
    },
  )
}

export default function OfficerDashboard() {
  const { user } = useAuth()

  const [data, setData] =
    useState<OfficerDashboardData | null>(null)

  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [reload, setReload] = useState(0)

  useEffect(() => {
    const controller = new AbortController()

    setLoading(true)
    setError('')

    officerService
      .getDashboard(controller.signal)
      .then((result) => {
        if (!controller.signal.aborted) {
          setData(result)
        }
      })
      .catch((err: unknown) => {
        if (!controller.signal.aborted) {
          setError(
            err instanceof Error
              ? err.message
              : 'Unable to load officer dashboard.',
          )
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) {
          setLoading(false)
        }
      })

    return () => controller.abort()
  }, [reload])

  const metrics = data
    ? extractMetrics(data)
    : []

  return (
    <>
      <div className="admin-page-heading">
        <span className="eyebrow">
          MUNICIPAL FIELD OPERATIONS
        </span>

        <h1>Officer Dashboard</h1>

        <p>
          Welcome, {user?.name}. Manage your assigned
          municipal complaints.
        </p>
      </div>

      <div className="officer-welcome-panel">
        <div className="feature-icon">
          <ShieldCheck size={29} />
        </div>

        <div>
          <h2>Municipal Service Workspace</h2>

          <p>
            Department #{user?.department_id ?? '—'}
          </p>

          <p>
            Review assigned grievances and update
            their resolution progress.
          </p>
        </div>

        <Link
          className="button button-primary"
          to="/officer/complaints"
        >
          View Assigned Complaints
          <ArrowRight size={17} />
        </Link>
      </div>

      <h2 className="admin-section-heading">
        Complaint Overview
      </h2>

      {loading ? (
        <div className="page-state" role="status">
          Loading officer dashboard...
        </div>
      ) : error ? (
        <div className="page-state">
          <p role="alert">{error}</p>

          <button
            className="button button-outline"
            onClick={() => setReload((n) => n + 1)}
          >
            Retry
          </button>
        </div>
      ) : metrics.length === 0 ? (
        <div className="page-state">
          No officer statistics available.
        </div>
      ) : (
        <div className="admin-stats-grid">
          {metrics.map(({ label, value }) => (
            <article
              key={label}
              className="stat-card"
            >
              <div className="stat-icon stat-teal">
                <Activity size={23} />
              </div>

              <p>{label}</p>

              <strong>
                {value.toLocaleString('en-IN')}
              </strong>
            </article>
          ))}
        </div>
      )}

      <h2 className="admin-section-heading">
        Quick Actions
      </h2>

      <Link
        className="feature-card officer-quick-action"
        to="/officer/complaints"
      >
        <div className="feature-icon">
          <ClipboardList size={25} />
        </div>

        <div>
          <h3>Manage Assigned Complaints</h3>

          <p>
            Inspect complaints, start work and
            record resolutions.
          </p>
        </div>

        <ArrowRight size={20} />
      </Link>
    </>
  )
}
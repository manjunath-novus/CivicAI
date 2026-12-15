import { useEffect, useState } from 'react'

import { Link } from 'react-router-dom'

import {
  Activity,
  Users,
  Building2,
  UserPlus,
  ArrowRight,
  ClipboardList,
} from 'lucide-react'

import {
  adminService,
} from '../../services/adminService'

import type {
  AdminDashboardData,
} from '../../types/admin'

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
  data: AdminDashboardData,
  prefix = '',
): Array<{ label: string; value: number }> {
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
          value as AdminDashboardData,
          label,
        )
      }

      return []
    },
  )
}

const actions = [
  {
    title: 'Manage Users',
    description: 'View registered CivicAI accounts.',
    path: '/admin/users',
    icon: Users,
  },
  {
  title: 'Manage Complaints',
  description:
    'Assign officers and manage municipal grievances.',
  path: '/admin/complaints',
  icon: ClipboardList,
},
  {
    title: 'Manage Departments',
    description: 'View and create municipal departments.',
    path: '/admin/departments',
    icon: Building2,
  },
  {
    title: 'Create Municipal Officer',
    description: 'Register an officer in a department.',
    path: '/admin/officers/new',
    icon: UserPlus,
  },
]

export default function AdminDashboard() {
  const [data, setData] =
    useState<AdminDashboardData | null>(null)

  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [reload, setReload] = useState(0)

  useEffect(() => {
    const controller = new AbortController()

    setLoading(true)
    setError('')

    adminService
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
              : 'Unable to load dashboard.',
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
          MUNICIPAL ADMINISTRATION
        </span>

        <h1>Administrator Dashboard</h1>

        <p>
          Monitor and manage CivicAI operations.
        </p>
      </div>

      {loading ? (
        <div className="page-state" role="status">
          Loading administrator dashboard...
        </div>
      ) : error ? (
        <div className="page-state">
          <p role="alert">{error}</p>

          <button
            className="button button-primary"
            onClick={() => setReload((n) => n + 1)}
          >
            Retry
          </button>
        </div>
      ) : metrics.length === 0 ? (
        <div className="page-state">
          No dashboard statistics available.
        </div>
      ) : (
        <div className="admin-stats-grid">
          {metrics.map(({ label, value }) => (
            <article
              className="stat-card"
              key={label}
            >
              <div className="stat-icon stat-teal">
                <Activity size={23} />
              </div>

              <p>{label}</p>
              <strong>{value.toLocaleString('en-IN')}</strong>
            </article>
          ))}
        </div>
      )}

      <h2 className="admin-section-heading">
        Quick Management
      </h2>

      <div className="admin-actions-grid">
        {actions.map(
          ({ title, description, path, icon: Icon }) => (
            <Link
              className="feature-card admin-action"
              key={path}
              to={path}
            >
              <div className="feature-icon">
                <Icon size={24} />
              </div>

              <h3>{title}</h3>
              <p>{description}</p>

              <ArrowRight size={18} />
            </Link>
          ),
          <Link
  to="/admin/analytics"
  className="button button-outline"
>
  View Municipal Analytics
</Link>
        )}
      </div>
    </>
  )
}
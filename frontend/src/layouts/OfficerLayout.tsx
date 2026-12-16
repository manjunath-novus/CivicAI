import {
  LayoutDashboard,
  ClipboardList,
  ShieldCheck,
} from 'lucide-react'

import {
  NavLink,
  Outlet,
} from 'react-router-dom'

import { useAuth } from '../hooks/useAuth'

import NotificationBell from '../components/notifications/NotificationBell'

const navigation = [
  {
    label: 'Overview',
    path: '/officer',
    icon: LayoutDashboard,
    end: true,
  },
  {
    label: 'Assigned Complaints',
    path: '/officer/complaints',
    icon: ClipboardList,
    end: false,
  },
]

export default function OfficerLayout() {
  const { user } = useAuth()

  return (
    <section className="admin-workspace officer-workspace">
      <aside className="admin-sidebar">
        <div className="admin-brand">
          <div className="admin-brand-icon">
            <ShieldCheck size={25} />
          </div>

          <div>
            <strong>Municipal Officer</strong>
            <small>CivicAI Officer Portal</small>
          </div>
        </div>

        <p className="admin-nav-heading">
          FIELD OPERATIONS
        </p>

        <nav aria-label="Officer navigation">
          {navigation.map(
            ({ label, path, icon: Icon, end }) => (
              <NavLink
                key={path}
                to={path}
                end={end}
                className={({ isActive }) =>
                  `admin-nav-link ${
                    isActive ? 'admin-nav-active' : ''
                  }`
                }
              >
                <Icon size={19} />
                {label}
              </NavLink>
            ),
          )}
        </nav>

        <div className="admin-sidebar-profile">
          <strong>{user?.name}</strong>

          <small>Municipal Officer</small>

          <small>
            Department #{user?.department_id ?? '—'}
          </small>

          {user && <NotificationBell />}
        </div>
      </aside>

      <div className="admin-content">
        <Outlet />
      </div>
    </section>
  )
}
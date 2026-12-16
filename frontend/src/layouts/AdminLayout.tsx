import {
  LayoutDashboard,
  Users,
  Building2,
  UserPlus,
  ShieldCheck,
  ClipboardList,
  ChartNoAxesCombined,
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
    path: '/admin',
    icon: LayoutDashboard,
    end: true,
  },
  {
    label: 'Complaints',
    path: '/admin/complaints',
    icon: ClipboardList,
    end: false,
  },
  {
    label: 'User Management',
    path: '/admin/users',
    icon: Users,
    end: false,
  },
  {
    label: 'Departments',
    path: '/admin/departments',
    icon: Building2,
    end: false,
  },
  {
    label: 'Create Officer',
    path: '/admin/officers/new',
    icon: UserPlus,
    end: false,
  },
  {
    label: 'Analytics',
    path: '/admin/analytics',
    icon: ChartNoAxesCombined,
    end: false,
  },
]

export default function AdminLayout() {
  const { user } = useAuth()

  return (
    <section className="admin-workspace">
      <aside className="admin-sidebar">
        <div className="admin-brand">
          <div className="admin-brand-icon">
            <ShieldCheck size={25} />
          </div>

          <div>
            <strong>Administration</strong>
            <small>CivicAI Management Portal</small>
          </div>
        </div>

        <p className="admin-nav-heading">
          MANAGEMENT
        </p>

        <nav aria-label="Administrator navigation">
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

          <small>Administrator</small>

          {user && <NotificationBell />}
        </div>
      </aside>

      <div className="admin-content">
        <Outlet />
      </div>
    </section>
  )
}
import { useState } from 'react'

import { Building2, Menu, X, Code, LogOut } from 'lucide-react'

import {
  Link,
  NavLink,
  Outlet,
  useNavigate,
  useLocation,
} from 'react-router-dom'

import { useAuth } from '../hooks/useAuth'
import NotificationBell from '../components/notifications/NotificationBell'

export default function PublicLayout() {
  const [menuOpen, setMenuOpen] = useState(false)
  const { user, logout, loading } = useAuth()
  const navigate = useNavigate()
  const { pathname } = useLocation()

  // The protected portal layouts have their own notification bell.
  const portalHasBell =
    (user?.role === 'admin' &&
      (pathname === '/admin' || pathname.startsWith('/admin/'))) ||
    (user?.role === 'officer' &&
      (pathname === '/officer' || pathname.startsWith('/officer/')))

  function handleLogout() {
    logout()
    setMenuOpen(false)
    navigate('/login', { replace: true })
  }

  return (
    <div className="site-wrapper">
      <header className="site-header">
        <div className="container header-inner">
          <Link
            to="/"
            className="brand"
            onClick={() => setMenuOpen(false)}
          >
            <span className="brand-icon">
              <Building2 size={25} />
            </span>
            <span>
              Civic<span className="brand-accent">AI</span>
              <small>SMART MUNICIPAL SERVICES</small>
            </span>
          </Link>

          <button
            className="mobile-menu-button"
            aria-label={menuOpen ? 'Close menu' : 'Open menu'}
            aria-expanded={menuOpen}
            onClick={() => setMenuOpen(!menuOpen)}
          >
            {menuOpen ? <X /> : <Menu />}
          </button>

          <nav
            aria-label="Main navigation"
            className={`main-nav ${menuOpen ? 'nav-open' : ''}`}
            onClick={() => setMenuOpen(false)}
          >
            <NavLink to="/" end>Home</NavLink>

            {(!user || user.role === 'citizen') && (
              <>
                <NavLink to="/complaints">Complaints</NavLink>
                <NavLink to="/chatbot">Chatbot</NavLink>
                <NavLink to="/assistant">AI Assistant</NavLink>
              </>
            )}

            {!loading && (
              user ? (
                <>
                  {user.role === 'admin' ? (
                    <NavLink to="/admin">Admin Portal</NavLink>
                  ) : user.role === 'officer' ? (
                    <NavLink to="/officer">Officer Portal</NavLink>
                  ) : (
                    <NavLink to="/dashboard">Dashboard</NavLink>
                  )}

                  {!portalHasBell && <NotificationBell />}

                  <button
                    className="button button-outline"
                    onClick={handleLogout}
                  >
                    <LogOut size={16} />
                    Sign Out
                  </button>
                </>
              ) : (
                <>
                  <NavLink to="/login">Sign In</NavLink>
                  <Link to="/register" className="button button-primary">
                    Get Started
                  </Link>
                </>
              )
            )}
          </nav>
        </div>
      </header>

      <main className="main-content">
        <Outlet />
      </main>

      <footer className="site-footer">
        <div className="container footer-inner">
          <div>
            <strong>CivicAI</strong>
            <p>AI-powered municipal grievance management.</p>
            <small>
              Academic demonstration project.
              Not an official government service.
            </small>
          </div>
          <a
            href="https://github.com/manjunath-novus/CivicAI"
            target="_blank"
            rel="noopener noreferrer"
            className="footer-link"
          >
            <Code size={18} />
            Source Code
          </a>
        </div>
      </footer>
    </div>
  )
}

import { useState } from 'react'
import type { FormEvent } from 'react'

import {
  Link,
  Navigate,
  useNavigate,
} from 'react-router-dom'

import {
  LogIn,
  Mail,
  LockKeyhole,
  Eye,
  EyeOff,
  ShieldCheck,
} from 'lucide-react'

import { useAuth } from '../hooks/useAuth'

export default function LoginPage() {
  const { login, user, loading } = useAuth()

  const navigate = useNavigate()

  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [showPassword, setShowPassword] =
    useState(false)

  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')

  if (loading) {
    return <div role="status">Verifying session...</div>
  }

  if (user) {
    return <Navigate to="/dashboard" replace />
  }

  async function handleSubmit(
    event: FormEvent<HTMLFormElement>,
  ) {
    event.preventDefault()

    if (submitting) return

    setError('')
    setSubmitting(true)

    try {
      await login({
        email: email.trim(),
        password,
      })

      navigate('/dashboard', { replace: true })
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Login failed.',
      )
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <section className="auth-page">
      <div className="auth-shell">
        <aside className="auth-aside">
          <div className="auth-aside-icon">
            <ShieldCheck size={38} />
          </div>

          <h2>Your community. Your voice.</h2>

          <p>
            Connect with municipal services and manage
            your grievances through CivicAI.
          </p>

          <div className="auth-aside-note">
            Secure, role-based access for citizens,
            administrators and municipal officers.
          </div>
        </aside>

        <div className="auth-card">
          <div className="feature-icon">
            <LogIn size={26} />
          </div>

          <h1>Sign In</h1>

          <p className="auth-subtitle">
            Welcome back to CivicAI.
          </p>

          {error && (
            <div className="form-error" role="alert">
              {error}
            </div>
          )}

          <form
            className="auth-form"
            onSubmit={handleSubmit}
          >
            <div className="form-field">
              <label htmlFor="email">Email address</label>

              <div className="input-wrapper">
                <Mail size={18} />

                <input
                  id="email"
                  type="email"
                  autoComplete="email"
                  placeholder="you@example.com"
                  value={email}
                  onChange={(event) =>
                    setEmail(event.target.value)
                  }
                  required
                />
              </div>
            </div>

            <div className="form-field">
              <label htmlFor="password">Password</label>

              <div className="input-wrapper">
                <LockKeyhole size={18} />

                <input
                  id="password"
                  type={showPassword ? 'text' : 'password'}
                  autoComplete="current-password"
                  placeholder="Enter your password"
                  value={password}
                  onChange={(event) =>
                    setPassword(event.target.value)
                  }
                  required
                />

                <button
                  type="button"
                  className="password-toggle"
                  aria-label={
                    showPassword
                      ? 'Hide password'
                      : 'Show password'
                  }
                  onClick={() =>
                    setShowPassword(!showPassword)
                  }
                >
                  {showPassword
                    ? <EyeOff size={18} />
                    : <Eye size={18} />}
                </button>
              </div>
            </div>

            <button
              className="button button-primary auth-submit"
              type="submit"
              disabled={submitting}
            >
              {submitting ? 'Signing in...' : 'Sign In'}
            </button>
          </form>

          <p className="auth-switch">
            New to CivicAI?{' '}
            <Link to="/register">Create an account</Link>
          </p>
        </div>
      </div>
    </section>
  )
}
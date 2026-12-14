import { useState } from 'react'
import type { FormEvent } from 'react'

import {
  Link,
  Navigate,
  useNavigate,
} from 'react-router-dom'

import {
  UserPlus,
  Building2,
  ShieldCheck,
} from 'lucide-react'

import { useAuth } from '../hooks/useAuth'

export default function RegisterPage() {
  const { register, user, loading } = useAuth()
  const navigate = useNavigate()

  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [phone, setPhone] = useState('')
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] =
    useState('')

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

    if (name.trim().length < 2) {
      setError('Please enter a valid full name.')
      return
    }

    if (!/^[6-9][0-9]{9}$/.test(phone)) {
      setError(
        'Enter a valid 10-digit Indian mobile number.',
      )
      return
    }

    if (password.length < 12 || !password.trim()) {
      setError(
        'Password must contain at least 12 characters.',
      )
      return
    }

    if (password !== confirmPassword) {
      setError('Passwords do not match.')
      return
    }

    setSubmitting(true)

    try {
      await register({
        name: name.trim(),
        email: email.trim(),
        phone,
        password,
      })

      navigate('/login', { replace: true })
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Registration failed.',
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
            <Building2 size={38} />
          </div>

          <h2>Build a better community.</h2>

          <p>
            Create your citizen account to report
            municipal problems, track complaints and
            access the intelligent assistant.
          </p>

          <div className="auth-aside-note">
            <ShieldCheck size={20} />
            Your account is registered with citizen access.
          </div>
        </aside>

        <div className="auth-card">
          <div className="feature-icon">
            <UserPlus size={26} />
          </div>

          <h1>Create an Account</h1>

          <p className="auth-subtitle">
            Register as a CivicAI citizen.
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
              <label htmlFor="name">Full name</label>

              <input
                id="name"
                value={name}
                onChange={(event) =>
                  setName(event.target.value)
                }
                autoComplete="name"
                placeholder="Enter your full name"
                minLength={2}
                maxLength={100}
                required
              />
            </div>

            <div className="form-field">
              <label htmlFor="email">Email address</label>

              <input
                id="email"
                type="email"
                value={email}
                onChange={(event) =>
                  setEmail(event.target.value)
                }
                autoComplete="email"
                placeholder="you@example.com"
                required
              />
            </div>

            <div className="form-field">
              <label htmlFor="phone">Mobile number</label>

              <input
                id="phone"
                type="tel"
                inputMode="numeric"
                autoComplete="tel-national"
                value={phone}
                onChange={(event) =>
                  setPhone(event.target.value)
                }
                maxLength={10}
                placeholder="10-digit mobile number"
                required
              />
            </div>

            <div className="form-field">
              <label htmlFor="password">Password</label>

              <input
                id="password"
                type="password"
                autoComplete="new-password"
                value={password}
                onChange={(event) =>
                  setPassword(event.target.value)
                }
                minLength={12}
                maxLength={128}
                required
              />

              <small>Minimum 12 characters.</small>
            </div>

            <div className="form-field">
              <label htmlFor="confirm-password">
                Confirm password
              </label>

              <input
                id="confirm-password"
                type="password"
                autoComplete="new-password"
                value={confirmPassword}
                onChange={(event) =>
                  setConfirmPassword(event.target.value)
                }
                required
              />
            </div>

            <button
              className="button button-primary auth-submit"
              type="submit"
              disabled={submitting}
            >
              {submitting
                ? 'Creating account...'
                : 'Create Account'}
            </button>
          </form>

          <p className="auth-switch">
            Already registered?{' '}
            <Link to="/login">Sign in</Link>
          </p>
        </div>
      </div>
    </section>
  )
}
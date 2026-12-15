import { useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'

import { UserPlus, ShieldCheck } from 'lucide-react'

import {
  adminService,
} from '../../services/adminService'

import type {
  Department,
} from '../../types/admin'

export default function CreateOfficer() {
  const [departments, setDepartments] =
    useState<Department[]>([])

  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [phone, setPhone] = useState('')
  const [password, setPassword] = useState('')
  const [departmentId, setDepartmentId] = useState('')

  const [loading, setLoading] = useState(true)
  const [submitting, setSubmitting] = useState(false)

  const [loadError, setLoadError] = useState('')
  const [formError, setFormError] = useState('')
  const [success, setSuccess] = useState('')
  const [reload, setReload] = useState(0)

  const requestInProgress = useRef(false)

  useEffect(() => {
    const controller = new AbortController()

    setLoading(true)
    setLoadError('')

    adminService
      .getDepartments(controller.signal)
      .then((result) => {
        if (!controller.signal.aborted) {
          setDepartments(
            result.filter(
              (department) => department.is_active,
            ),
          )
        }
      })
      .catch((err: unknown) => {
        if (!controller.signal.aborted) {
          setLoadError(
            err instanceof Error
              ? err.message
              : 'Unable to load departments.',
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

  async function handleSubmit(
    event: FormEvent<HTMLFormElement>,
  ) {
    event.preventDefault()

    if (
      requestInProgress.current ||
      loading ||
      loadError
    ) {
      return
    }

    setFormError('')
    setSuccess('')

    if (name.trim().length < 2) {
      setFormError('Enter a valid officer name.')
      return
    }

    if (!/^[6-9][0-9]{9}$/.test(phone)) {
      setFormError(
        'Enter a valid 10-digit Indian mobile number.',
      )
      return
    }

    if (
      password.length < 12 ||
      password.length > 128 ||
      !password.trim()
    ) {
      setFormError(
        'Password must contain 12–128 characters.',
      )
      return
    }

    const selectedDepartment = departments.find(
      (department) =>
        department.id === Number(departmentId),
    )

    if (!selectedDepartment) {
      setFormError(
        'Select an active municipal department.',
      )
      return
    }

    requestInProgress.current = true
    setSubmitting(true)

    try {
      const officer =
        await adminService.createOfficer({
          name: name.trim(),
          email: email.trim(),
          phone,
          password,
          department_id: selectedDepartment.id,
        })

      setSuccess(
        `Officer ${officer.name} created successfully.`,
      )

      setName('')
      setEmail('')
      setPhone('')
      setDepartmentId('')
    } catch (err) {
      setFormError(
        err instanceof Error
          ? err.message
          : 'Unable to create officer.',
      )
    } finally {
      setPassword('')
      requestInProgress.current = false
      setSubmitting(false)
    }
  }

  return (
    <>
      <div className="admin-page-heading">
        <h1>Create Municipal Officer</h1>

        <p>
          Register an officer and assign a municipal
          department.
        </p>
      </div>

      <div className="admin-management-grid">
        <div className="content-card">
          <div className="feature-icon">
            <UserPlus size={25} />
          </div>

          <h2>Officer Information</h2>

          {formError && (
            <div role="alert" className="form-error">
              {formError}
            </div>
          )}

          {success && (
            <div role="status" className="success-message">
              {success}
            </div>
          )}

          {loadError && (
            <div className="form-error">
              <p role="alert">{loadError}</p>

              <button
                className="button button-outline"
                onClick={() => setReload((n) => n + 1)}
              >
                Retry Departments
              </button>
            </div>
          )}

          <form
            className="auth-form"
            onSubmit={handleSubmit}
          >
            <div className="form-field">
              <label htmlFor="officer-name">
                Full name
              </label>

              <input
                id="officer-name"
                value={name}
                onChange={(event) =>
                  setName(event.target.value)
                }
                minLength={2}
                maxLength={100}
                required
              />
            </div>

            <div className="form-field">
              <label htmlFor="officer-email">
                Email address
              </label>

              <input
                id="officer-email"
                type="email"
                value={email}
                onChange={(event) =>
                  setEmail(event.target.value)
                }
                required
              />
            </div>

            <div className="form-field">
              <label htmlFor="officer-phone">
                Mobile number
              </label>

              <input
                id="officer-phone"
                type="tel"
                inputMode="numeric"
                maxLength={10}
                value={phone}
                onChange={(event) =>
                  setPhone(event.target.value)
                }
                required
              />
            </div>

            <div className="form-field">
              <label htmlFor="officer-password">
                Initial password
              </label>

              <input
                id="officer-password"
                type="password"
                autoComplete="new-password"
                minLength={12}
                maxLength={128}
                value={password}
                onChange={(event) =>
                  setPassword(event.target.value)
                }
                required
              />

              <small>Minimum 12 characters.</small>
            </div>

            <div className="form-field">
              <label htmlFor="officer-department">
                Department
              </label>

              <select
                id="officer-department"
                value={departmentId}
                disabled={loading || Boolean(loadError)}
                onChange={(event) =>
                  setDepartmentId(event.target.value)
                }
                required
              >
                <option value="">
                  {loading
                    ? 'Loading departments...'
                    : 'Select department'}
                </option>

                {departments.map((department) => (
                  <option
                    value={department.id}
                    key={department.id}
                  >
                    {department.name}
                  </option>
                ))}
              </select>
            </div>

            <button
              type="submit"
              className="button button-primary"
              disabled={
                submitting ||
                loading ||
                Boolean(loadError) ||
                departments.length === 0
              }
            >
              {submitting
                ? 'Creating officer...'
                : 'Create Officer'}
            </button>
          </form>
        </div>

        <aside className="content-card guidance-card">
          <ShieldCheck size={27} />

          <h3>Officer Access</h3>

          <ul>
            <li>
              Officers are assigned to one department.
            </li>

            <li>
              Officers can access authorized complaints.
            </li>

            <li>
              Officer accounts cannot perform
              administrator-only operations.
            </li>

            <li>
              Share initial credentials securely.
            </li>
          </ul>

          <div className="guidance-note">
            Account roles and department permissions
            are enforced by the backend.
          </div>
        </aside>
      </div>
    </>
  )
}
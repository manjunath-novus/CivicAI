import { useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'

import {
  Building2,
  Plus,
} from 'lucide-react'

import {
  adminService,
} from '../../services/adminService'

import type {
  Department,
} from '../../types/admin'

export default function AdminDepartments() {
  const [departments, setDepartments] =
    useState<Department[]>([])

  const [name, setName] = useState('')
  const [description, setDescription] = useState('')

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
          setDepartments(result)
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

    if (requestInProgress.current) return

    setFormError('')
    setSuccess('')

    if (name.trim().length < 2) {
      setFormError('Enter a valid department name.')
      return
    }

    requestInProgress.current = true
    setSubmitting(true)

    try {
      const department =
        await adminService.createDepartment({
          name: name.trim(),
          description: description.trim(),
        })

      setSuccess(
        `${department.name} created successfully.`,
      )

      setName('')
      setDescription('')
      setReload((n) => n + 1)
    } catch (err) {
      setFormError(
        err instanceof Error
          ? err.message
          : 'Unable to create department.',
      )
    } finally {
      requestInProgress.current = false
      setSubmitting(false)
    }
  }

  return (
    <>
      <div className="admin-page-heading">
        <h1>Department Management</h1>

        <p>
          View municipal departments and create new ones.
        </p>
      </div>

      <div className="admin-management-grid">
        <div className="content-card">
          <h2>Available Departments</h2>

          {loading ? (
            <div role="status" className="page-state">
              Loading departments...
            </div>
          ) : loadError ? (
            <div className="page-state">
              <p role="alert">{loadError}</p>

              <button
                className="button button-outline"
                onClick={() => setReload((n) => n + 1)}
              >
                Retry
              </button>
            </div>
          ) : departments.length === 0 ? (
            <div className="page-state">
              No departments available.
            </div>
          ) : (
            <div className="department-list">
              {departments.map((department) => (
                <article
                  className="department-item"
                  key={department.id}
                >
                  <div className="complaint-icon">
                    <Building2 size={21} />
                  </div>

                  <div>
                    <h3>{department.name}</h3>

                    <p>
                      {department.description ||
                        'No description provided.'}
                    </p>

                    <small>ID: {department.id}</small>
                  </div>
                </article>
              ))}
            </div>
          )}
        </div>

        <div className="content-card">
          <div className="feature-icon">
            <Plus size={24} />
          </div>

          <h2>Create Department</h2>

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

          <form
            className="auth-form"
            onSubmit={handleSubmit}
          >
            <div className="form-field">
              <label htmlFor="department-name">
                Department name
              </label>

              <input
                id="department-name"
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
              <label htmlFor="department-description">
                Department description
              </label>

              <textarea
                id="department-description"
                rows={4}
                maxLength={500}
                value={description}
                onChange={(event) =>
                  setDescription(event.target.value)
                }
              />
            </div>

            <button
              type="submit"
              className="button button-primary"
              disabled={submitting}
            >
              {submitting
                ? 'Creating department...'
                : 'Create Department'}
            </button>
          </form>
        </div>
      </div>
    </>
  )
}
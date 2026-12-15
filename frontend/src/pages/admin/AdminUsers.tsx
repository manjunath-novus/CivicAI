import { useEffect, useState } from 'react'

import { Search } from 'lucide-react'

import {
  adminService,
} from '../../services/adminService'

import type {
  User,
  UserRole,
} from '../../types/auth'

export default function AdminUsers() {
  const [users, setUsers] = useState<User[]>([])

  const [search, setSearch] = useState('')

  const [role, setRole] =
    useState<UserRole | ''>('')

  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [reload, setReload] = useState(0)

  useEffect(() => {
    const controller = new AbortController()

    setLoading(true)
    setError('')

    adminService
      .getUsers(controller.signal)
      .then((result) => {
        if (!controller.signal.aborted) {
          setUsers(result)
        }
      })
      .catch((err: unknown) => {
        if (!controller.signal.aborted) {
          setError(
            err instanceof Error
              ? err.message
              : 'Unable to load users.',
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

  const query = search.trim().toLowerCase()

  const filteredUsers = users.filter((user) => {
    const matchesRole =
      !role || user.role === role

    const matchesSearch =
      !query ||
      user.name.toLowerCase().includes(query) ||
      user.email.toLowerCase().includes(query)

    return matchesRole && matchesSearch
  })

  return (
    <>
      <div className="admin-page-heading">
        <h1>User Management</h1>

        <p>
          View registered citizen, officer and
          administrator accounts.
        </p>
      </div>

      <div className="admin-table-toolbar">
        <div className="input-wrapper">
          <Search size={18} />

          <input
            aria-label="Search users"
            placeholder="Search by name or email..."
            value={search}
            onChange={(event) =>
              setSearch(event.target.value)
            }
          />
        </div>

        <select
          aria-label="Filter users by role"
          value={role}
          onChange={(event) =>
            setRole(
              event.target.value as UserRole | '',
            )
          }
        >
          <option value="">All roles</option>
          <option value="citizen">Citizen</option>
          <option value="officer">Officer</option>
          <option value="admin">Administrator</option>
        </select>
      </div>

      {loading ? (
        <div className="page-state" role="status">
          Loading users...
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
      ) : (
        <div className="content-card">
          <p className="results-count">
            Showing {filteredUsers.length} of{' '}
            {users.length} loaded users
          </p>

          {filteredUsers.length === 0 ? (
            <div className="page-state">
              No users found.
            </div>
          ) : (
            <div className="admin-table-wrapper">
              <table className="admin-table">
                <thead>
                  <tr>
                    <th>Name</th>
                    <th>Email</th>
                    <th>Role</th>
                    <th>Department</th>
                    <th>Status</th>
                  </tr>
                </thead>

                <tbody>
                  {filteredUsers.map((user) => (
                    <tr key={user.id}>
                      <td>
                        <strong>{user.name}</strong>
                      </td>

                      <td>{user.email}</td>

                      <td>
                        <span
                          className={`role-label role-${user.role}`}
                        >
                          {user.role}
                        </span>
                      </td>

                      <td>
                        {user.department_id ?? '—'}
                      </td>

                      <td>
                        <span
                          className={
                            user.is_active
                              ? 'status-badge status-resolved'
                              : 'status-badge status-rejected'
                          }
                        >
                          {user.is_active
                            ? 'Active'
                            : 'Inactive'}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}
    </>
  )
}
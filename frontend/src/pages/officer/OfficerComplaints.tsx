import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'

import { Link } from 'react-router-dom'

import {
  Search,
  ClipboardList,
  ChevronLeft,
  ChevronRight,
  Eye,
} from 'lucide-react'

import ComplaintStatus from '../../components/ComplaintStatus'

import {
  officerService,
} from '../../services/officerService'

import {
  CATEGORY_LABELS,
  STATUS_LABELS,
} from '../../types/complaint'

import {
  PRIORITY_LABELS,
} from '../../types/adminComplaint'

import type {
  ComplaintSummary,
  ComplaintCategory,
  ComplaintPriority,
  ComplaintStatus as Status,
} from '../../types/complaint'

const PAGE_SIZE = 10

export default function OfficerComplaints() {
  const [complaints, setComplaints] =
    useState<ComplaintSummary[]>([])

  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(0)

  const [searchInput, setSearchInput] = useState('')
  const [search, setSearch] = useState('')

  const [category, setCategory] =
    useState<ComplaintCategory | ''>('')

  const [status, setStatus] =
    useState<Status | ''>('')

  const [priority, setPriority] =
    useState<ComplaintPriority | ''>('')

  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [searchError, setSearchError] = useState('')
  const [reload, setReload] = useState(0)

  useEffect(() => {
    const controller = new AbortController()

    async function loadComplaints() {
      setLoading(true)
      setError('')

      try {
        const result = await officerService.list(
          {
            skip: page * PAGE_SIZE,
            limit: PAGE_SIZE,
            search: search || undefined,
            category: category || undefined,
            status: status || undefined,
            priority: priority || undefined,
          },
          controller.signal,
        )

        if (controller.signal.aborted) return

        const lastPage = Math.max(
          0,
          Math.ceil(result.total / PAGE_SIZE) - 1,
        )

        if (page > lastPage) {
          setPage(lastPage)
          return
        }

        setComplaints(result.items)
        setTotal(result.total)
      } catch (err) {
        if (!controller.signal.aborted) {
          setError(
            err instanceof Error
              ? err.message
              : 'Unable to load assigned complaints.',
          )
        }
      } finally {
        if (!controller.signal.aborted) {
          setLoading(false)
        }
      }
    }

    void loadComplaints()

    return () => controller.abort()
  }, [
    page,
    search,
    category,
    status,
    priority,
    reload,
  ])

  function handleSearch(
    event: FormEvent<HTMLFormElement>,
  ) {
    event.preventDefault()

    const query = searchInput.trim()

    setSearchError('')

    if (query.length === 1) {
      setSearchError(
        'Search must contain at least 2 characters.',
      )
      return
    }

    setSearch(query)
    setPage(0)
  }

  function clearFilters() {
    setSearchInput('')
    setSearch('')
    setCategory('')
    setStatus('')
    setPriority('')
    setSearchError('')
    setPage(0)
  }

  const totalPages = Math.max(
    1,
    Math.ceil(total / PAGE_SIZE),
  )

  return (
    <>
      <div className="admin-page-heading">
        <span className="eyebrow">
          MUNICIPAL SERVICE REQUESTS
        </span>

        <h1>Assigned Complaints</h1>

        <p>
          Review complaints assigned to your account
          and manage their resolution progress.
        </p>
      </div>

      <div className="admin-complaint-toolbar">
        <form
          className="complaint-search"
          onSubmit={handleSearch}
        >
          <input
            aria-label="Search complaints"
            placeholder="Search assigned complaints..."
            value={searchInput}
            maxLength={200}
            onChange={(event) =>
              setSearchInput(event.target.value)
            }
          />

          <button
            type="submit"
            className="button button-outline"
            aria-label="Search"
          >
            <Search size={18} />
          </button>
        </form>

        <select
          aria-label="Filter by category"
          value={category}
          onChange={(event) => {
            setCategory(
              event.target.value as ComplaintCategory | '',
            )
            setPage(0)
          }}
        >
          <option value="">All categories</option>

          {Object.entries(CATEGORY_LABELS).map(
            ([value, label]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ),
          )}
        </select>

        <select
          aria-label="Filter by status"
          value={status}
          onChange={(event) => {
            setStatus(
              event.target.value as Status | '',
            )
            setPage(0)
          }}
        >
          <option value="">All statuses</option>

          {Object.entries(STATUS_LABELS).map(
            ([value, label]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ),
          )}
        </select>

        <select
          aria-label="Filter by priority"
          value={priority}
          onChange={(event) => {
            setPriority(
              event.target.value as ComplaintPriority | '',
            )
            setPage(0)
          }}
        >
          <option value="">All priorities</option>

          {Object.entries(PRIORITY_LABELS).map(
            ([value, label]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ),
          )}
        </select>

        <button
          type="button"
          className="button button-outline"
          onClick={clearFilters}
        >
          Clear Filters
        </button>
      </div>

      {searchError && (
        <p role="alert" className="form-error">
          {searchError}
        </p>
      )}

      {loading ? (
        <div className="page-state" role="status">
          Loading assigned complaints...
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
      ) : complaints.length === 0 ? (
        <div className="content-card page-state">
          <ClipboardList size={42} />

          <h3>No assigned complaints found</h3>

          <p>
            New assignments will appear here.
            Try adjusting your filters.
          </p>
        </div>
      ) : (
        <div className="content-card">
          <div className="admin-list-summary">
            <h2>Your Complaints</h2>

            <span className="muted-text">
              {total} complaints
            </span>
          </div>

          <p className="results-count">
            Showing {page * PAGE_SIZE + 1}–
            {page * PAGE_SIZE + complaints.length} of{' '}
            {total} complaints
          </p>

          <div className="admin-table-wrapper">
            <table className="admin-table">
              <thead>
                <tr>
                  <th>Complaint</th>
                  <th>Category</th>
                  <th>Priority</th>
                  <th>Status</th>
                  <th>Action</th>
                </tr>
              </thead>

              <tbody>
                {complaints.map((complaint) => (
                  <tr key={complaint.id}>
                    <td>
                      <strong>
                        {complaint.title}
                      </strong>

                      <small className="table-reference">
                        {complaint.reference_id}
                      </small>

                      <small className="table-reference">
                        {new Date(
                          complaint.created_at,
                        ).toLocaleDateString('en-IN')}
                      </small>
                    </td>

                    <td>
                      {CATEGORY_LABELS[complaint.category]}
                    </td>

                    <td>
                      <span
                        className={`priority-text priority-${complaint.priority}`}
                      >
                        {PRIORITY_LABELS[complaint.priority]}
                      </span>
                    </td>

                    <td>
                      <ComplaintStatus
                        status={complaint.status}
                      />
                    </td>

                    <td>
                      <Link
                        className="admin-view-link"
                        to={`/officer/complaints/${complaint.id}`}
                        aria-label={`View complaint ${complaint.reference_id}`}
                      >
                        <Eye size={17} />
                        View
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="pagination">
            <button
              className="button button-outline"
              disabled={page === 0}
              onClick={() => setPage((n) => n - 1)}
            >
              <ChevronLeft size={18} />
              Previous
            </button>

            <span>
              Page {page + 1} of {totalPages}
            </span>

            <button
              className="button button-outline"
              disabled={page + 1 >= totalPages}
              onClick={() => setPage((n) => n + 1)}
            >
              Next
              <ChevronRight size={18} />
            </button>
          </div>
        </div>
      )}
    </>
  )
}
import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'

import {
  Plus,
  Search,
  ClipboardList,
  ChevronLeft,
  ChevronRight,
} from 'lucide-react'

import {
  Link,
  useNavigate,
} from 'react-router-dom'

import ComplaintCard from '../components/ComplaintCard'

import {
  complaintService,
} from '../services/complaintService'

import {
  CATEGORY_LABELS,
  STATUS_LABELS,
} from '../types/complaint'

import type {
  ComplaintSummary,
  ComplaintCategory,
  ComplaintStatus,
} from '../types/complaint'

const PAGE_SIZE = 9

export default function ComplaintsPage() {
  const navigate = useNavigate()

  const [complaints, setComplaints] =
    useState<ComplaintSummary[]>([])

  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(0)

  const [searchInput, setSearchInput] = useState('')
  const [search, setSearch] = useState('')

  const [category, setCategory] =
    useState<ComplaintCategory | ''>('')

  const [status, setStatus] =
    useState<ComplaintStatus | ''>('')

  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [reloadKey, setReloadKey] = useState(0)

  const [reference, setReference] = useState('')
  const [tracking, setTracking] = useState(false)
  const [trackingError, setTrackingError] =
    useState('')

  useEffect(() => {
    const controller = new AbortController()

    async function loadComplaints() {
      setLoading(true)
      setError('')

      try {
        const result = await complaintService.list(
          {
            skip: page * PAGE_SIZE,
            limit: PAGE_SIZE,
            search: search || undefined,
            category: category || undefined,
            status: status || undefined,
          },
          controller.signal,
        )

        if (!controller.signal.aborted) {
          setComplaints(result.items)
          setTotal(result.total)
        }
      } catch (err) {
        if (!controller.signal.aborted) {
          setError(
            err instanceof Error
              ? err.message
              : 'Unable to load complaints.',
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
    reloadKey,
  ])

  function handleSearch(
    event: FormEvent<HTMLFormElement>,
  ) {
    event.preventDefault()

    setPage(0)
    setSearch(searchInput.trim())
  }

  async function handleTrack(
    event: FormEvent<HTMLFormElement>,
  ) {
    event.preventDefault()

    if (tracking) return

    setTrackingError('')
    setTracking(true)

    try {
      const complaint =
        await complaintService.getByReference(reference)

      navigate(`/complaints/${complaint.id}`)
    } catch (err) {
      setTrackingError(
        err instanceof Error
          ? err.message
          : 'Complaint could not be found.',
      )
    } finally {
      setTracking(false)
    }
  }

  function clearFilters() {
    setSearchInput('')
    setSearch('')
    setCategory('')
    setStatus('')
    setPage(0)
  }

  const totalPages = Math.max(
    1,
    Math.ceil(total / PAGE_SIZE),
  )

  return (
    <section className="container dashboard-page">
      <div className="page-heading">
        <div>
          <span className="eyebrow">
            CITIZEN SERVICES
          </span>

          <h1>My Complaints</h1>

          <p className="muted-text">
            Manage and track your municipal grievances.
          </p>
        </div>

        <Link
          to="/complaints/new"
          className="button button-primary"
        >
          <Plus size={18} />
          New Complaint
        </Link>
      </div>

      <div className="tracking-panel">
        <div>
          <h3>Track by reference number</h3>

          <p className="muted-text">
            Enter the reference provided when registering
            your complaint.
          </p>
        </div>

        <form
          className="tracking-form"
          onSubmit={handleTrack}
        >
          <input
            aria-label="Complaint reference number"
            placeholder="CIV-2026-XXXXXXXXXXXX"
            value={reference}
            onChange={(event) =>
              setReference(event.target.value)
            }
            required
            maxLength={21}
          />

          <button
            className="button button-primary"
            disabled={tracking}
          >
            {tracking ? 'Tracking...' : 'Track'}
          </button>
        </form>

        {trackingError && (
          <div role="alert" className="form-error">
            {trackingError}
          </div>
        )}
      </div>

      <div className="complaint-filters">
        <form
          className="complaint-search"
          onSubmit={handleSearch}
        >
          <input
            aria-label="Search complaints"
            placeholder="Search complaints..."
            value={searchInput}
            minLength={2}
            maxLength={200}
            onChange={(event) =>
              setSearchInput(event.target.value)
            }
          />

          <button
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
              event.target.value as ComplaintStatus | '',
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

        <button
          className="button button-outline"
          onClick={clearFilters}
        >
          Clear Filters
        </button>
      </div>

      {loading ? (
        <div className="page-state" role="status">
          Loading complaints...
        </div>
      ) : error ? (
        <div className="page-state">
          <p role="alert">{error}</p>

          <button
            className="button button-primary"
            onClick={() => setReloadKey((key) => key + 1)}
          >
            Retry
          </button>
        </div>
      ) : complaints.length === 0 ? (
        <div className="page-state">
          <ClipboardList size={42} />

          <h3>No complaints found</h3>

          <p>
            Register a complaint or adjust your filters.
          </p>

          <Link
            to="/complaints/new"
            className="button button-primary"
          >
            Register Complaint
          </Link>
        </div>
      ) : (
        <>
          <p className="results-count">
            Showing {page * PAGE_SIZE + 1}–
            {page * PAGE_SIZE + complaints.length} of{' '}
            {total} complaints
          </p>

          <div className="complaint-grid">
            {complaints.map((complaint) => (
              <ComplaintCard
                complaint={complaint}
                key={complaint.id}
              />
            ))}
          </div>

          <div className="pagination">
            <button
              className="button button-outline"
              disabled={page === 0}
              onClick={() => setPage((value) => value - 1)}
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
              onClick={() => setPage((value) => value + 1)}
            >
              Next
              <ChevronRight size={18} />
            </button>
          </div>
        </>
      )}
    </section>
  )
}
import { useEffect, useState } from 'react'

import {
  Link,
  useParams,
  useLocation,
} from 'react-router-dom'

import {
  ArrowLeft,
  CalendarDays,
  Clock,
  CheckCircle,
} from 'lucide-react'
import ComplaintAttachments from '../components/attachments/ComplaintAttachments'
import ComplaintStatus from '../components/ComplaintStatus'
import ComplaintLocation from '../components/maps/ComplaintLocation'
import {
  complaintService,
} from '../services/complaintService'

import {
  CATEGORY_LABELS,
  STATUS_LABELS,
} from '../types/complaint'

import type {
  Complaint,
  ComplaintHistory,
  ComplaintStatus as Status,
} from '../types/complaint'

export default function ComplaintDetailsPage() {
  const { id } = useParams()
  const location = useLocation()

  const complaintId = Number(id)

  const validId =
    Number.isSafeInteger(complaintId) &&
    complaintId > 0

  const [complaint, setComplaint] =
    useState<Complaint | null>(null)

  const [history, setHistory] =
    useState<ComplaintHistory[]>([])

  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [actionError, setActionError] = useState('')
  const [historyError, setHistoryError] = useState('')
  const [updating, setUpdating] = useState(false)
  const [reloadKey, setReloadKey] = useState(0)

  useEffect(() => {
    if (!validId) return

    const controller = new AbortController()

    async function loadComplaint() {
      setLoading(true)
      setError('')
      setHistoryError('')
      setComplaint(null)
      setHistory([])

      try {
        const result = await complaintService.getById(
          complaintId,
          controller.signal,
        )

        if (controller.signal.aborted) return

        setComplaint(result)

        try {
          const records =
            await complaintService.getHistory(
              complaintId,
              controller.signal,
            )

          if (!controller.signal.aborted) {
            setHistory(records)
          }
        } catch {
          if (!controller.signal.aborted) {
            setHistoryError(
              'Unable to load status history.',
            )
          }
        }
      } catch (err) {
        if (!controller.signal.aborted) {
          setError(
            err instanceof Error
              ? err.message
              : 'Unable to load complaint.',
          )
        }
      } finally {
        if (!controller.signal.aborted) {
          setLoading(false)
        }
      }
    }

    void loadComplaint()

    return () => controller.abort()
  }, [complaintId, validId, reloadKey])

  async function updateStatus(status: Status) {
    if (updating) return

    setActionError('')
    setUpdating(true)

    try {
      const updated =
        await complaintService.updateStatus(
          complaintId,
          status,
        )

      setComplaint(updated)

      try {
        const records =
          await complaintService.getHistory(complaintId)

        setHistory(records)
        setHistoryError('')
      } catch {
        setHistoryError(
          'Status updated, but history could not be refreshed.',
        )
      }
    } catch (err) {
      setActionError(
        err instanceof Error
          ? err.message
          : 'Unable to update complaint status.',
      )
    } finally {
      setUpdating(false)
    }
  }

  if (!validId) {
    return (
      <section className="container page-state">
        <h1>Invalid complaint ID</h1>

        <Link to="/complaints">
          Back to My Complaints
        </Link>
      </section>
    )
  }

  if (loading) {
    return (
      <div className="page-state" role="status">
        Loading complaint...
      </div>
    )
  }

  if (error || !complaint) {
    return (
      <section className="container page-state">
        <p role="alert">
          {error || 'Complaint not found.'}
        </p>

        <button
          className="button button-outline"
          onClick={() => setReloadKey((key) => key + 1)}
        >
          Retry
        </button>

        <Link to="/complaints">
          Back to My Complaints
        </Link>
      </section>
    )
  }

  return (
    <section className="container dashboard-page">
      <Link className="back-link" to="/complaints">
        <ArrowLeft size={18} />
        Back to My Complaints
      </Link>

      {location.state?.created && (
        <div className="success-message" role="status">
          <CheckCircle size={20} />
          Complaint registered successfully.
        </div>
      )}

      <div className="page-heading">
        <div>
          <span className="eyebrow">
            {complaint.reference_id}
          </span>

          <h1>{complaint.title}</h1>

          <p className="muted-text">
            {CATEGORY_LABELS[complaint.category]}
          </p>
        </div>

        <ComplaintStatus status={complaint.status} />
      </div>

      <div className="complaint-detail-layout">
        <div className="content-card">
          <h2>Complaint Details</h2>

          <div className="detail-section">
            <h3>Description</h3>
            <p>{complaint.description}</p>
          </div>

          <div className="detail-section">
  <ComplaintLocation
    address={complaint.address}
    latitude={complaint.latitude}
    longitude={complaint.longitude}
  />
</div>

          <div className="detail-grid">
            <div>
              <small>Priority</small>

              <strong
                className={`priority-text priority-${complaint.priority}`}
              >
                {complaint.priority}
              </strong>
            </div>

            <div>
              <small>Department ID</small>

              <strong>
                {complaint.department_id ?? 'Not assigned'}
              </strong>
            </div>

            <div>
              <small>Officer ID</small>

              <strong>
                {complaint.officer_id ?? 'Not assigned'}
              </strong>
            </div>

            <div>
              <small>
                <CalendarDays size={15} />
                Submitted
              </small>

              <strong>
                {new Date(
                  complaint.created_at,
                ).toLocaleString('en-IN')}
              </strong>
            </div>
          </div>

          {complaint.status === 'resolved' && (
            <div className="resolution-actions">
              <h3>Was your issue resolved?</h3>

              <p className="muted-text">
                Close the complaint if satisfied, or
                reopen it if the problem remains.
              </p>

              {actionError && (
                <div className="form-error" role="alert">
                  {actionError}
                </div>
              )}

              <div className="resolution-buttons">
                <button
                  className="button button-primary"
                  disabled={updating}
                  onClick={() => updateStatus('closed')}
                >
                  Close Complaint
                </button>

                <button
                  className="button button-outline"
                  disabled={updating}
                  onClick={() => updateStatus('in_progress')}
                >
                  Reopen Complaint
                </button>
              </div>
            </div>
          )}
        </div>

        <aside className="content-card">
          <h2>Status History</h2>

          {historyError ? (
            <p role="alert">{historyError}</p>
          ) : history.length === 0 ? (
            <p className="muted-text">
              No status history available.
            </p>
          ) : (
            <div className="history-timeline">
              {history.map((entry) => (
                <div className="history-entry" key={entry.id}>
                  <div className="history-icon">
                    <Clock size={18} />
                  </div>

                  <div>
                    <strong>
                      {STATUS_LABELS[entry.new_status]}
                    </strong>

                    <small>
                      {new Date(
                        entry.created_at,
                      ).toLocaleString('en-IN')}
                    </small>

                    {entry.remarks && (
                      <p>{entry.remarks}</p>
                    )}
                  </div>
                </div>
              ))}
              <ComplaintAttachments
  complaintId={complaint.id}
  uploadKind={
    complaint.status === 'pending'
      ? 'complaint_evidence'
      : undefined
  }
/>
            </div>
          )}
        </aside>
      </div>
    </section>
  )
}
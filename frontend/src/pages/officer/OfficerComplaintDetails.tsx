import {
  useEffect,
  useRef,
  useState,
} from 'react'

import {
  Link,
  useParams,
} from 'react-router-dom'

import {
  ArrowLeft,
  Clock,
  PlayCircle,
  CheckCircle,
  ShieldCheck,
} from 'lucide-react'
import ComplaintAttachments from '../../components/attachments/ComplaintAttachments'
import ComplaintStatus from '../../components/ComplaintStatus'
import ComplaintLocation from '../../components/maps/ComplaintLocation'
import {
  officerService,
} from '../../services/officerService'

import type {
  OfficerStatusUpdate,
} from '../../services/officerService'

import {
  CATEGORY_LABELS,
  STATUS_LABELS,
} from '../../types/complaint'

import {
  PRIORITY_LABELS,
} from '../../types/adminComplaint'

import type {
  Complaint,
  ComplaintHistory,
} from '../../types/complaint'

interface WorkspaceProps {
  complaintId: number
}

function OfficerComplaintWorkspace({
  complaintId,
}: WorkspaceProps) {
  const [complaint, setComplaint] =
    useState<Complaint | null>(null)

  const [history, setHistory] =
    useState<ComplaintHistory[]>([])

  const [loading, setLoading] = useState(true)
  const [updating, setUpdating] = useState(false)

  const [loadError, setLoadError] = useState('')
  const [historyError, setHistoryError] = useState('')
  const [actionError, setActionError] = useState('')
  const [success, setSuccess] = useState('')

  const [needsRefresh, setNeedsRefresh] =
    useState(false)

  const [confirmResolution, setConfirmResolution] =
    useState(false)

  const [reload, setReload] = useState(0)

  const requestInProgress = useRef(false)

  useEffect(() => {
    const controller = new AbortController()
    const signal = controller.signal

    async function loadWorkspace() {
      setLoading(true)
      setLoadError('')
      setHistoryError('')
      setHistory([])

      try {
        const result =
          await officerService.getById(
            complaintId,
            signal,
          )

        if (signal.aborted) return

        setComplaint(result)
        setNeedsRefresh(false)
        setConfirmResolution(false)

        try {
          const records =
            await officerService.getHistory(
              complaintId,
              signal,
            )

          if (!signal.aborted) {
            setHistory(records)
          }
        } catch {
          if (!signal.aborted) {
            setHistoryError(
              'Unable to load status history.',
            )
          }
        }
      } catch (err) {
        if (!signal.aborted) {
          setComplaint(null)

          setLoadError(
            err instanceof Error
              ? err.message
              : 'Unable to load complaint.',
          )
        }
      } finally {
        if (!signal.aborted) {
          setLoading(false)
        }
      }
    }

    void loadWorkspace()

    return () => controller.abort()
  }, [complaintId, reload])

  async function updateStatus(
    nextStatus: OfficerStatusUpdate,
  ) {
    if (
      !complaint ||
      needsRefresh ||
      requestInProgress.current
    ) {
      return
    }

    const allowed =
      (
        complaint.status === 'assigned' &&
        nextStatus === 'in_progress'
      ) ||
      (
        complaint.status === 'in_progress' &&
        nextStatus === 'resolved'
      )

    if (!allowed) return

    requestInProgress.current = true

    setUpdating(true)
    setActionError('')
    setSuccess('')
    setConfirmResolution(false)

    try {
      const updated =
        await officerService.updateStatus(
          complaintId,
          nextStatus,
        )

      setComplaint(updated)

      setSuccess(
        nextStatus === 'in_progress'
          ? 'Complaint work started successfully.'
          : 'Complaint resolved successfully.',
      )

      try {
        const records =
          await officerService.getHistory(
            complaintId,
          )

        setHistory(records)
        setHistoryError('')
      } catch {
        setHistoryError(
          'Status updated, but history could not be refreshed.',
        )
      }
    } catch (err) {
      setNeedsRefresh(true)

      setActionError(
        err instanceof Error
          ? err.message
          : 'Unable to update complaint status.',
      )
    } finally {
      requestInProgress.current = false
      setUpdating(false)
    }
  }

  function refreshComplaint() {
    setActionError('')
    setSuccess('')
    setConfirmResolution(false)
    setReload((n) => n + 1)
  }

  if (loading) {
    return (
      <div className="page-state" role="status">
        Loading complaint details...
      </div>
    )
  }

  if (loadError || !complaint) {
    return (
      <div className="page-state">
        <p role="alert">
          {loadError || 'Complaint not found.'}
        </p>

        <button
          className="button button-outline"
          onClick={refreshComplaint}
        >
          Retry
        </button>

        <Link to="/officer/complaints">
          Back to Assigned Complaints
        </Link>
      </div>
    )
  }

  const canStart =
    complaint.status === 'assigned'

  const canResolve =
    complaint.status === 'in_progress'

  return (
    <>
      <Link
        className="back-link"
        to="/officer/complaints"
      >
        <ArrowLeft size={18} />
        Back to Assigned Complaints
      </Link>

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

        <ComplaintStatus
          status={complaint.status}
        />
      </div>

      {success && (
        <div
          className="success-message"
          role="status"
        >
          {success}
        </div>
      )}

      {actionError && (
        <div
          className="form-error admin-action-error"
          role="alert"
        >
          <div>
            <p>{actionError}</p>

            <small>
              Refresh the complaint before attempting
              another status update.
            </small>
          </div>

          <button
            type="button"
            className="button button-outline"
            disabled={updating}
            onClick={refreshComplaint}
          >
            Refresh Complaint
          </button>
        </div>
      )}

      <div className="admin-complaint-detail-grid">
        <div className="content-card">
          <h2>Complaint Information</h2>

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
              <small>Department ID</small>

              <strong>
                {complaint.department_id ?? '—'}
              </strong>
            </div>

            <div>
              <small>Assigned Officer ID</small>

              <strong>
                {complaint.officer_id ?? '—'}
              </strong>
            </div>

            <div>
              <small>Priority</small>

              <strong
                className={`priority-text priority-${complaint.priority}`}
              >
                {PRIORITY_LABELS[complaint.priority]}
              </strong>
            </div>

            <div>
              <small>Registered</small>

              <strong>
                {new Date(
                  complaint.created_at,
                ).toLocaleString('en-IN')}
              </strong>
            </div>

            <div>
              <small>Last Updated</small>

              <strong>
                {new Date(
                  complaint.updated_at,
                ).toLocaleString('en-IN')}
              </strong>
            </div>

            {complaint.resolved_at && (
              <div>
                <small>Resolved At</small>

                <strong>
                  {new Date(
                    complaint.resolved_at,
                  ).toLocaleString('en-IN')}
                </strong>
              </div>
            )}
          </div>
        </div>

        <aside className="admin-complaint-actions">
          <div className="content-card">
            <div className="action-card-heading">
              <ShieldCheck size={22} />

              <h2>Resolution Workflow</h2>
            </div>

            <div className="officer-workflow">
              <div
                className={
                  canStart
                    ? 'workflow-step workflow-current'
                    : 'workflow-step'
                }
              >
                <ClipboardStep number={1} />

                <div>
                  <strong>Assigned</strong>
                  <small>Complaint received</small>
                </div>
              </div>

              <div
                className={
                  canResolve
                    ? 'workflow-step workflow-current'
                    : 'workflow-step'
                }
              >
                <ClipboardStep number={2} />

                <div>
                  <strong>In Progress</strong>
                  <small>Municipal work underway</small>
                </div>
              </div>

              <div
                className={
                  complaint.status === 'resolved' ||
                  complaint.status === 'closed'
                    ? 'workflow-step workflow-current'
                    : 'workflow-step'
                }
              >
                <ClipboardStep number={3} />

                <div>
                  <strong>Resolved</strong>
                  <small>Municipal work completed</small>
                </div>
              </div>
            </div>

            {canStart && (
              <button
                type="button"
                className="button button-primary"
                disabled={updating || needsRefresh}
                onClick={() =>
                  void updateStatus('in_progress')
                }
              >
                <PlayCircle size={19} />

                {updating
                  ? 'Updating...'
                  : 'Start Work'}
              </button>
            )}

            {canResolve && !confirmResolution && (
              <button
                type="button"
                className="button button-primary"
                disabled={updating || needsRefresh}
                onClick={() =>
                  setConfirmResolution(true)
                }
              >
                <CheckCircle size={19} />
                Resolve Complaint
              </button>
            )}

            {canResolve && confirmResolution && (
              <div className="officer-confirmation">
                <p>
                  Confirm that the required municipal
                  work has been completed.
                </p>

                <button
                  type="button"
                  className="button button-primary"
                  disabled={updating || needsRefresh}
                  onClick={() =>
                    void updateStatus('resolved')
                  }
                >
                  Confirm Resolution
                </button>

                <button
                  type="button"
                  className="button button-outline"
                  disabled={updating}
                  onClick={() =>
                    setConfirmResolution(false)
                  }
                >
                  Cancel
                </button>
              </div>
            )}

            {!canStart && !canResolve && (
              <p className="muted-text">
                No officer status actions are available
                for this complaint.
              </p>
            )}
          </div>

          <div className="content-card guidance-card">
            <ShieldCheck size={25} />

            <h3>Officer Responsibilities</h3>

            <ul>
              <li>
                Review complaint details before
                starting work.
              </li>

              <li>
                Update the complaint when work begins.
              </li>

              <li>
                Mark complaints resolved only after
                completing the required work.
              </li>

              <li>
                Citizens can review the resolution
                and close or reopen their complaint.
              </li>
            </ul>
          </div>
        </aside>

        <div className="content-card">
          <h2>Status History</h2>

          {historyError ? (
            <>
              <p role="alert">{historyError}</p>

              <button
                className="button button-outline"
                disabled={updating}
                onClick={refreshComplaint}
              >
                Refresh History
              </button>
            </>
          ) : history.length === 0 ? (
            <p className="muted-text">
              No status history available.
            </p>
          ) : (
            <div className="history-timeline">
              {history.map((entry) => (
                <div
                  className="history-entry"
                  key={entry.id}
                >
                  <div className="history-icon">
                    <Clock size={18} />
                  </div>

                  <div>
                    <strong>
                      {entry.old_status
                        ? `${STATUS_LABELS[entry.old_status]} → `
                        : ''}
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
            </div>
          )}
               </div>
      </div>

      <ComplaintAttachments
        complaintId={complaint.id}
        uploadKind={
          complaint.status === 'in_progress'
            ? 'resolution_evidence'
            : undefined
        }
      />
    </>
  )
}

function ClipboardStep({
  number,
}: {
  number: number
}) {
  return (
    <span className="workflow-step-number">
      {number}
    </span>
  )
}

export default function OfficerComplaintDetails() {
  const { id } = useParams()

  const complaintId = Number(id)

  if (
    !Number.isSafeInteger(complaintId) ||
    complaintId <= 0
  ) {
    return (
      <div className="page-state">
        <h1>Invalid complaint ID</h1>

        <Link to="/officer/complaints">
          Back to Assigned Complaints
        </Link>
      </div>
    )
  }

  return (
    <OfficerComplaintWorkspace
      key={complaintId}
      complaintId={complaintId}
    />
  )
}
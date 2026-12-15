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
  UserRound,
  Clock,
  ShieldCheck,
} from 'lucide-react'

import ComplaintStatus from '../../components/ComplaintStatus'
import ComplaintLocation from '../../components/maps/ComplaintLocation'
import {
  adminComplaintService,
} from '../../services/adminComplaintService'

import {
  adminService,
} from '../../services/adminService'

import {
  CATEGORY_LABELS,
  STATUS_LABELS,
} from '../../types/complaint'

import {
  PRIORITY_LABELS,
  ADMIN_STATUS_TRANSITIONS,
  isTerminalStatus,
} from '../../types/adminComplaint'

import type {
  Complaint,
  ComplaintHistory,
  ComplaintPriority,
  ComplaintStatus as Status,
} from '../../types/complaint'

import type {
  User,
} from '../../types/auth'
import ComplaintAttachments from '../../components/attachments/ComplaintAttachments'

interface WorkspaceProps {
  complaintId: number
}

function ComplaintWorkspace({
  complaintId,
}: WorkspaceProps) {
  const [complaint, setComplaint] =
    useState<Complaint | null>(null)

  const [history, setHistory] =
    useState<ComplaintHistory[]>([])

  const [users, setUsers] =
    useState<User[]>([])

  const [officerId, setOfficerId] =
    useState('')

  const [priority, setPriority] =
    useState<ComplaintPriority>('medium')

  const [nextStatus, setNextStatus] =
    useState<Status | ''>('')

  const [loading, setLoading] = useState(true)

  const [updating, setUpdating] =
    useState(false)

  const [loadError, setLoadError] =
    useState('')

  const [historyError, setHistoryError] =
    useState('')

  const [officerError, setOfficerError] =
    useState('')

  const [actionError, setActionError] =
    useState('')

  const [success, setSuccess] =
    useState('')

  const [reload, setReload] = useState(0)

  const requestInProgress = useRef(false)

  useEffect(() => {
    const controller = new AbortController()
    const signal = controller.signal

    async function loadWorkspace() {
      setLoading(true)
      setLoadError('')
      setHistoryError('')
      setOfficerError('')

      try {
        const result =
          await adminComplaintService.getById(
            complaintId,
            signal,
          )

        if (signal.aborted) return

        setComplaint(result)
        setPriority(result.priority)
        setNextStatus('')
        setOfficerId('')

        const [historyResult, usersResult] =
          await Promise.allSettled([
            adminComplaintService.getHistory(
              complaintId,
              signal,
            ),
            adminService.getUsers(signal),
          ])

        if (signal.aborted) return

        if (historyResult.status === 'fulfilled') {
          setHistory(historyResult.value)
        } else {
          setHistory([])
          setHistoryError(
            'Unable to load status history.',
          )
        }

        if (usersResult.status === 'fulfilled') {
          setUsers(usersResult.value)
        } else {
          setUsers([])
          setOfficerError(
            'Unable to load eligible officers.',
          )
        }
      } catch (err) {
        if (!signal.aborted) {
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

  async function runMutation(
    action: () => Promise<Complaint>,
    successMessage: string,
  ) {
    if (requestInProgress.current) return

    requestInProgress.current = true

    setUpdating(true)
    setActionError('')
    setSuccess('')

    try {
      const updated = await action()

      setComplaint(updated)
      setPriority(updated.priority)
      setNextStatus('')
      setOfficerId('')
      setSuccess(successMessage)

      try {
        const records =
          await adminComplaintService.getHistory(
            complaintId,
          )

        setHistory(records)
        setHistoryError('')
      } catch {
        setHistoryError(
          'Complaint updated, but history could not be refreshed.',
        )
      }
    } catch (err) {
      setActionError(
        err instanceof Error
          ? err.message
          : 'Unable to update complaint.',
      )
    } finally {
      requestInProgress.current = false
      setUpdating(false)
    }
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
          onClick={() => setReload((n) => n + 1)}
        >
          Retry
        </button>

        <Link to="/admin/complaints">
          Back to Complaints
        </Link>
      </div>
    )
  }

  const terminal =
    isTerminalStatus(complaint.status)

  const canAssign =
    complaint.status === 'pending' ||
    complaint.status === 'assigned'

  const allowedStatuses =
    ADMIN_STATUS_TRANSITIONS[complaint.status] ?? []

  const eligibleOfficers = users.filter(
    (user) =>
      user.role === 'officer' &&
      user.is_active &&
      complaint.department_id !== null &&
      user.department_id === complaint.department_id &&
      user.id !== complaint.officer_id,
  )

  const assignedOfficer = users.find(
    (user) => user.id === complaint.officer_id,
  )

  function handleAssign() {
    const selected = eligibleOfficers.find(
      (officer) =>
        officer.id === Number(officerId),
    )

    if (!canAssign || !selected) return

    void runMutation(
      () =>
        adminComplaintService.assignOfficer(
          complaintId,
          selected.id,
        ),
      'Officer assigned successfully.',
    )
  }

  function handlePriorityUpdate() {
    if (
      !complaint ||
      terminal ||
      priority === complaint.priority
    ) {
      return
    }

    void runMutation(
      () =>
        adminComplaintService.updatePriority(
          complaintId,
          priority,
        ),
      'Complaint priority updated successfully.',
    )
  }

  function handleStatusUpdate() {
    if (
      !nextStatus ||
      !allowedStatuses.includes(nextStatus)
    ) {
      return
    }

    const status = nextStatus

    void runMutation(
      () =>
        adminComplaintService.updateStatus(
          complaintId,
          status,
        ),
      'Complaint status updated successfully.',
    )
  }

  return (
    <>
      <Link
        className="back-link"
        to="/admin/complaints"
      >
        <ArrowLeft size={18} />
        Back to Complaints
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
          {actionError}

          <button
            type="button"
            className="button button-outline"
            disabled={updating}
            onClick={() => {
              setActionError('')
              setSuccess('')
              setReload((n) => n + 1)
            }}
          >
            Refresh Complaint
          </button>
        </div>
      )}

      <div className="admin-complaint-detail-grid">
        <div className="content-card">
          <h2>Complaint Information</h2>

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
              <small>Citizen ID</small>
              <strong>{complaint.citizen_id}</strong>
            </div>

            <div>
              <small>Department ID</small>
              <strong>
                {complaint.department_id ?? 'Not assigned'}
              </strong>
            </div>

            <div>
              <small>Assigned Officer</small>

              <strong>
                {assignedOfficer?.name ??
                  (complaint.officer_id
                    ? `Officer #${complaint.officer_id}`
                    : 'Unassigned')}
              </strong>
            </div>

            <div>
              <small>Current Priority</small>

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
          </div>
        </div>

        <aside className="admin-complaint-actions">
          <div className="content-card">
            <div className="action-card-heading">
              <UserRound size={21} />
              <h2>Officer Assignment</h2>
            </div>

            {!canAssign ? (
              <p className="muted-text">
                Assignment is unavailable for the
                current complaint status.
              </p>
            ) : officerError ? (
              <p role="alert">{officerError}</p>
            ) : eligibleOfficers.length === 0 ? (
              <p className="muted-text">
                No eligible officers found in the
                loaded department records.
              </p>
            ) : (
              <div className="auth-form">
                <div className="form-field">
                  <label htmlFor="assign-officer">
                    Select officer
                  </label>

                  <select
                    id="assign-officer"
                    value={officerId}
                    disabled={updating}
                    onChange={(event) =>
                      setOfficerId(event.target.value)
                    }
                  >
                    <option value="">
                      Select an eligible officer
                    </option>

                    {eligibleOfficers.map((officer) => (
                      <option
                        key={officer.id}
                        value={officer.id}
                      >
                        {officer.name}
                      </option>
                    ))}
                  </select>
                </div>

                <button
                  type="button"
                  className="button button-primary"
                  disabled={updating || !officerId}
                  onClick={handleAssign}
                >
                  Assign Officer
                </button>
              </div>
            )}
          </div>

          <div className="content-card">
            <div className="action-card-heading">
              <ShieldCheck size={21} />
              <h2>Manage Priority</h2>
            </div>

            {terminal ? (
              <p className="muted-text">
                Terminal complaints cannot be modified.
              </p>
            ) : (
              <div className="auth-form">
                <div className="form-field">
                  <label htmlFor="complaint-priority">
                    Complaint priority
                  </label>

                  <select
                    id="complaint-priority"
                    value={priority}
                    disabled={updating}
                    onChange={(event) =>
                      setPriority(
                        event.target.value as ComplaintPriority,
                      )
                    }
                  >
                    {Object.entries(PRIORITY_LABELS).map(
                      ([value, label]) => (
                        <option key={value} value={value}>
                          {label}
                        </option>
                      ),
                    )}
                  </select>
                </div>

                <button
                  type="button"
                  className="button button-primary"
                  disabled={
                    updating ||
                    priority === complaint.priority
                  }
                  onClick={handlePriorityUpdate}
                >
                  Update Priority
                </button>
              </div>
            )}
          </div>

          <div className="content-card">
            <div className="action-card-heading">
              <Clock size={21} />
              <h2>Manage Status</h2>
            </div>

            {allowedStatuses.length === 0 ? (
              <p className="muted-text">
                No administrator status transitions
                are available.
              </p>
            ) : (
              <div className="auth-form">
                <div className="form-field">
                  <label htmlFor="next-status">
                    New complaint status
                  </label>

                  <select
                    id="next-status"
                    value={nextStatus}
                    disabled={updating}
                    onChange={(event) =>
                      setNextStatus(
                        event.target.value as Status | '',
                      )
                    }
                  >
                    <option value="">
                      Select new status
                    </option>

                    {allowedStatuses.map((status) => (
                      <option
                        key={status}
                        value={status}
                      >
                        {STATUS_LABELS[status]}
                      </option>
                    ))}
                  </select>
                </div>

                {nextStatus === 'rejected' && (
                  <p className="admin-warning">
                    Rejection is terminal and cannot
                    be undone through this workflow.
                  </p>
                )}

                <button
                  type="button"
                  className="button button-primary"
                  disabled={updating || !nextStatus}
                  onClick={handleStatusUpdate}
                >
                  Update Status
                </button>
              </div>
            )}
          </div>
        </aside>

        <div className="content-card">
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
        <ComplaintAttachments
  complaintId={complaint.id}
  uploadKind={
    complaint.status === 'pending'
      ? 'complaint_evidence'
      : undefined
  }
/>
      </div>
      <ComplaintAttachments
  complaintId={complaint.id}
/>
    </>
  )
}

export default function AdminComplaintDetails() {
  const { id } = useParams()

  const complaintId = Number(id)

  if (
    !Number.isSafeInteger(complaintId) ||
    complaintId <= 0
  ) {
    return (
      <div className="page-state">
        <h1>Invalid complaint ID</h1>

        <Link to="/admin/complaints">
          Back to Complaints
        </Link>
      </div>
    )
  }

  return (
    <ComplaintWorkspace
      key={complaintId}
      complaintId={complaintId}
    />
  )
}
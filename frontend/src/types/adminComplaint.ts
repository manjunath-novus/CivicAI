import type {
  ComplaintFilters,
  ComplaintPriority,
  ComplaintStatus,
} from './complaint'

export interface AdminComplaintFilters
  extends ComplaintFilters {
  department_id?: number
  officer_id?: number
}

export interface ComplaintAssignment {
  officer_id: number
}

export interface ComplaintPriorityUpdate {
  priority: ComplaintPriority
}

export interface ComplaintStatusUpdate {
  status: ComplaintStatus
}

export const PRIORITY_LABELS: Record<
  ComplaintPriority,
  string
> = {
  low: 'Low',
  medium: 'Medium',
  high: 'High',
  critical: 'Critical',
}

export const ADMIN_STATUS_TRANSITIONS: Record<
  ComplaintStatus,
  ComplaintStatus[]
> = {
  pending: ['rejected'],
  assigned: ['in_progress', 'rejected'],
  in_progress: ['resolved', 'rejected'],
  resolved: ['in_progress'],
  closed: [],
  rejected: [],
}

export function isTerminalStatus(
  status: ComplaintStatus,
): boolean {
  return status === 'closed' || status === 'rejected'
}
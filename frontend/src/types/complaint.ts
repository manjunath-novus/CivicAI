export type ComplaintCategory =
  | 'pothole'
  | 'garbage'
  | 'streetlight'
  | 'water_supply'
  | 'drainage'
  | 'sanitation'
  | 'public_property'
  | 'other'

export type ComplaintStatus =
  | 'pending'
  | 'assigned'
  | 'in_progress'
  | 'resolved'
  | 'closed'
  | 'rejected'

export type ComplaintPriority =
  | 'low'
  | 'medium'
  | 'high'
  | 'critical'

export interface ComplaintSummary {
  id: number
  reference_id: string
  title: string
  category: ComplaintCategory
  priority: ComplaintPriority
  status: ComplaintStatus
  citizen_id: number
  department_id: number | null
  officer_id: number | null
  created_at: string
  updated_at: string
}

export interface Complaint extends ComplaintSummary {
  description: string
  address: string
  latitude: number | null
  longitude: number | null
  resolved_at: string | null
}

export interface ComplaintCreate {
  title: string
  description: string
  category: ComplaintCategory
  address: string
  latitude?: number
  longitude?: number
}

export interface ComplaintFilters {
  category?: ComplaintCategory
  status?: ComplaintStatus
  priority?: ComplaintPriority
  search?: string
  skip?: number
  limit?: number
}

export interface ComplaintList {
  items: ComplaintSummary[]
  total: number
}

export interface ComplaintHistory {
  id: number
  old_status: ComplaintStatus | null
  new_status: ComplaintStatus
  changed_by: number
  remarks: string | null
  created_at: string
}

export const CATEGORY_LABELS: Record<
  ComplaintCategory,
  string
> = {
  pothole: 'Roads & Potholes',
  garbage: 'Garbage & Waste',
  streetlight: 'Streetlights',
  water_supply: 'Water Supply',
  drainage: 'Drainage',
  sanitation: 'Sanitation',
  public_property: 'Public Property',
  other: 'Other Issues',
}

export const STATUS_LABELS: Record<
  ComplaintStatus,
  string
> = {
  pending: 'Pending',
  assigned: 'Assigned',
  in_progress: 'In Progress',
  resolved: 'Resolved',
  closed: 'Closed',
  rejected: 'Rejected',
}
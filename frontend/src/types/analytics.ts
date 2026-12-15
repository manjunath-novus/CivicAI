export interface AnalyticsDateRange {
  start_date: string
  end_date: string
}

export interface CountMetric {
  name: string
  count: number
}

export interface AnalyticsOverview {
  date_range: AnalyticsDateRange

  total_complaints: number
  active_complaints: number

  pending_complaints: number
  assigned_complaints: number
  in_progress_complaints: number

  resolved_complaints: number
  closed_complaints: number
  rejected_complaints: number

  completed_complaints: number
  completion_rate: number

  average_resolution_hours: number | null
  resolution_sample_count: number

  by_status: CountMetric[]
  by_category: CountMetric[]
  by_priority: CountMetric[]
}

export interface DepartmentMetric {
  department_id: number | null
  department_name: string

  total_complaints: number
  active_complaints: number
  completed_complaints: number
  rejected_complaints: number

  completion_rate: number

  average_resolution_hours: number | null
  resolution_sample_count: number
}

export interface DepartmentAnalytics {
  date_range: AnalyticsDateRange
  departments: DepartmentMetric[]
}

export type TrendGranularity =
  | 'daily'
  | 'monthly'

export interface TrendPoint {
  period: string
  count: number
}

export interface ComplaintTrends {
  date_range: AnalyticsDateRange
  granularity: TrendGranularity
  total_complaints: number
  points: TrendPoint[]
}

export interface AnalyticsReport {
  overview: AnalyticsOverview
  departments: DepartmentAnalytics
  trends: ComplaintTrends
}

export const MAX_REPORT_DAYS = 366

const DAY_MS = 24 * 60 * 60 * 1000

export const METRIC_LABELS: Record<string, string> = {
  pending: 'Pending',
  assigned: 'Assigned',
  in_progress: 'In Progress',
  resolved: 'Resolved',
  closed: 'Closed',
  rejected: 'Rejected',

  pothole: 'Roads & Potholes',
  garbage: 'Garbage & Waste',
  streetlight: 'Streetlights',
  water_supply: 'Water Supply',
  drainage: 'Drainage',
  sanitation: 'Sanitation',
  public_property: 'Public Property',
  other: 'Other Issues',

  low: 'Low',
  medium: 'Medium',
  high: 'High',
  critical: 'Critical',
}

export const METRIC_COLORS: Record<string, string> = {
  pending: '#d97706',
  assigned: '#2563eb',
  in_progress: '#7c3aed',
  resolved: '#0d9488',
  closed: '#15803d',
  rejected: '#dc2626',

  low: '#64748b',
  medium: '#2563eb',
  high: '#ea580c',
  critical: '#dc2626',
}

export function metricLabel(
  name: string,
): string {
  return METRIC_LABELS[name] ??
    name.replaceAll('_', ' ')
}

export function recentDateRange(
  days = 30,
  now = new Date(),
): AnalyticsDateRange {
  const end = new Date(now.getTime())

  const start = new Date(now.getTime())

  start.setUTCDate(
    start.getUTCDate() - (days - 1),
  )

  return {
    start_date: start.toISOString().slice(0, 10),
    end_date: end.toISOString().slice(0, 10),
  }
}

function parseDate(
  value: string,
): number {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(value)) {
    return Number.NaN
  }

  if (value.startsWith('0000-')) {
    return Number.NaN
  }

  const parsed = new Date(
    `${value}T00:00:00Z`,
  )

  const timestamp = parsed.getTime()

  if (
    !Number.isFinite(timestamp) ||
    parsed.toISOString().slice(0, 10) !== value
  ) {
    return Number.NaN
  }

  return timestamp
}

export function validateDateRange(
  range: AnalyticsDateRange,
): string | null {
  const start = parseDate(
    range.start_date,
  )

  const end = parseDate(
    range.end_date,
  )

  if (
    !Number.isFinite(start) ||
    !Number.isFinite(end)
  ) {
    return 'Enter a valid start and end date.'
  }

  if (start > end) {
    return 'Start date must not be after end date.'
  }

  if (range.end_date === '9999-12-31') {
    return 'End date is outside supported range.'
  }

  const days =
    (end - start) / DAY_MS + 1

  if (days > MAX_REPORT_DAYS) {
    return 'Date range must not exceed 366 days.'
  }

  return null
}

export function formatCount(
  count: number,
): string {
  return count.toLocaleString('en-IN')
}

export function formatRate(
  rate: number,
): string {
  return `${rate.toFixed(1)}%`
}

export function formatResolutionHours(
  hours: number | null,
): string {
  return hours === null
    ? 'N/A'
    : `${hours.toFixed(1)} h`
}
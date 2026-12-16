export interface Notification {
  id: number
  complaint_id: number | null
  event_type: string
  title: string
  message: string
  created_at: string
  read_at: string | null
}

export interface NotificationList {
  items: Notification[]
  total: number
}

export interface NotificationFilters {
  skip?: number
  limit?: number
  unread_only?: boolean
}

export interface UnreadCount {
  unread_count: number
}

export interface MarkAllReadResult {
  updated_count: number
}

export const NOTIFICATION_CHANGED_EVENT =
  'civicai:notifications-changed'

export const NOTIFICATION_POLL_INTERVAL = 30_000

export function formatNotificationTime(
  timestamp: string,
): string {
  // SQLite may return UTC timestamps without an offset.
  const normalized =
    /(?:Z|[+-]\d{2}:\d{2})$/i.test(timestamp)
      ? timestamp
      : `${timestamp}Z`

  const date = new Date(normalized)

  if (Number.isNaN(date.getTime())) {
    return timestamp
  }

  return date.toLocaleString('en-IN')
}
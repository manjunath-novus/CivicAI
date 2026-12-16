import { apiRequest } from './api'

import {
  NOTIFICATION_CHANGED_EVENT,
} from '../types/notification'

import type {
  Notification,
  NotificationList,
  NotificationFilters,
  UnreadCount,
  MarkAllReadResult,
} from '../types/notification'

const BASE = '/notifications'

function notifyChanged() {
  window.dispatchEvent(
    new Event(NOTIFICATION_CHANGED_EVENT),
  )
}

export const notificationService = {
  list(
    filters: NotificationFilters = {},
    signal?: AbortSignal,
  ): Promise<NotificationList> {
    const query = new URLSearchParams({
      skip: String(filters.skip ?? 0),
      limit: String(filters.limit ?? 20),
      unread_only: String(
        filters.unread_only ?? false,
      ),
    })

    return apiRequest<NotificationList>(
      `${BASE}?${query}`,
      { signal },
    )
  },

  unreadCount(
    signal?: AbortSignal,
  ): Promise<UnreadCount> {
    return apiRequest<UnreadCount>(
      `${BASE}/unread-count`,
      { signal },
    )
  },

  async markRead(
    id: number,
  ): Promise<Notification> {
    const result = await apiRequest<Notification>(
      `${BASE}/${id}/read`,
      { method: 'PATCH' },
    )

    notifyChanged()

    return result
  },

  async markAllRead(): Promise<MarkAllReadResult> {
    const result =
      await apiRequest<MarkAllReadResult>(
        `${BASE}/read-all`,
        { method: 'PATCH' },
      )

    notifyChanged()

    return result
  },
}
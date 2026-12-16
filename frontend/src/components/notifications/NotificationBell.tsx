import { useEffect, useState } from 'react'

import { Bell } from 'lucide-react'

import { Link } from 'react-router-dom'

import {
  notificationService,
} from '../../services/notificationService'

import {
  NOTIFICATION_CHANGED_EVENT,
  NOTIFICATION_POLL_INTERVAL,
} from '../../types/notification'

export default function NotificationBell() {
  const [count, setCount] =
    useState<number | null>(null)

  useEffect(() => {
    let active = true
    let request: AbortController | null = null

    async function refresh() {
      request?.abort()

      const controller = new AbortController()
      request = controller

      try {
        const result =
          await notificationService.unreadCount(
            controller.signal,
          )

        if (
          active &&
          !controller.signal.aborted
        ) {
          setCount(result.unread_count)
        }
      } catch {
        if (
          active &&
          !controller.signal.aborted
        ) {
          setCount(null)
        }
      }
    }

    void refresh()

    const timer = window.setInterval(
      () => void refresh(),
      NOTIFICATION_POLL_INTERVAL,
    )

    const handleChange = () => void refresh()

    window.addEventListener(
      NOTIFICATION_CHANGED_EVENT,
      handleChange,
    )

    return () => {
      active = false
      request?.abort()

      window.clearInterval(timer)

      window.removeEventListener(
        NOTIFICATION_CHANGED_EVENT,
        handleChange,
      )
    }
  }, [])

  return (
    <Link
      to="/notifications"
      className="notification-bell"
      aria-label={
        count === null
          ? 'Notifications'
          : `Notifications, ${count} unread`
      }
    >
      <Bell size={22} />

      {count !== null && count > 0 && (
        <span className="notification-count">
          {count > 99 ? '99+' : count}
        </span>
      )}
    </Link>
  )
}
import {
  useEffect,
  useRef,
  useState,
} from 'react'

import {
  Bell,
  CheckCheck,
  RefreshCw,
} from 'lucide-react'

import {
  notificationService,
} from '../services/notificationService'

import {
  formatNotificationTime,
} from '../types/notification'

import type {
  NotificationList,
} from '../types/notification'

const PAGE_SIZE = 20

interface ResultState {
  key: string
  data: NotificationList | null
  error: string
}

export default function NotificationsPage() {
  const [page, setPage] = useState(0)
  const [unreadOnly, setUnreadOnly] = useState(false)
  const [revision, setRevision] = useState(0)

  const [result, setResult] =
    useState<ResultState | null>(null)

  const [mutating, setMutating] = useState(false)

  const [mutationError, setMutationError] =
    useState('')

  const mutationRef = useRef(false)

  const key = `${page}:${unreadOnly}:${revision}`

  useEffect(() => {
    const controller = new AbortController()

    notificationService.list(
      {
        skip: page * PAGE_SIZE,
        limit: PAGE_SIZE,
        unread_only: unreadOnly,
      },
      controller.signal,
    )
      .then((data) => {
        if (!controller.signal.aborted) {
          setResult({
            key,
            data,
            error: '',
          })
        }
      })
      .catch((error: unknown) => {
        if (!controller.signal.aborted) {
          setResult({
            key,
            data: null,
            error: error instanceof Error
              ? error.message
              : 'Unable to load notifications.',
          })
        }
      })

    return () => controller.abort()
  }, [page, unreadOnly, revision, key])

  const current =
    result?.key === key ? result : null

  const data = current?.data

  function refresh() {
    setRevision((value) => value + 1)
  }

  async function markRead(id?: number) {
    if (mutationRef.current) return

    mutationRef.current = true

    setMutating(true)
    setMutationError('')

    try {
      if (id === undefined) {
        await notificationService.markAllRead()
      } else {
        await notificationService.markRead(id)
      }

      setPage(0)
      refresh()

    } catch (error) {
      setMutationError(
        error instanceof Error
          ? error.message
          : 'Unable to update notifications.',
      )
    } finally {
      mutationRef.current = false
      setMutating(false)
    }
  }

  return (
    <section className="notifications-page">
      <header className="notifications-header">
        <Bell size={30} />

        <div>
          <h1>Notifications</h1>

          <p>
            Complaint updates and municipal assignments.
          </p>
        </div>

        <button
          type="button"
          className="button button-outline"
          onClick={refresh}
          disabled={mutating}
        >
          <RefreshCw size={17} />
          Refresh Notifications
        </button>

        <button
          type="button"
          className="button button-primary"
          disabled={mutating}
          onClick={() => void markRead()}
        >
          <CheckCheck size={17} />
          Mark All as Read
        </button>
      </header>

      <div className="notifications-filters">
        <label>
          <input
            type="checkbox"
            checked={unreadOnly}
            disabled={mutating}
            onChange={(event) => {
              setUnreadOnly(event.target.checked)
              setPage(0)
            }}
          />
          Unread only
        </label>

        {data && (
          <small>
            {data.total} notifications
          </small>
        )}
      </div>

      {mutationError && (
        <p role="alert" className="form-error">
          {mutationError}
        </p>
      )}

      {!current ? (
        <p role="status">
          Loading notifications...
        </p>
      ) : current.error ? (
        <div role="alert">
          <p>{current.error}</p>

          <button
            type="button"
            className="button button-outline"
            onClick={refresh}
          >
            Retry Notifications
          </button>
        </div>
      ) : data ? (
        <>
          {data.items.length === 0 ? (
            <p className="notifications-empty">
              No notifications available.
            </p>
          ) : (
            <div className="notifications-list">
              {data.items.map((notification) => (
                <article
                  key={notification.id}
                  className={
                    `notification-item ${
                      notification.read_at
                        ? ''
                        : 'notification-unread'
                    }`
                  }
                >
                  <div className="notification-content">
                    <h2>{notification.title}</h2>

                    <p>{notification.message}</p>

                    <small>
                      {formatNotificationTime(
                        notification.created_at,
                      )}
                      {' · '}
                      {notification.read_at
                        ? 'Read'
                        : 'Unread'}
                    </small>
                  </div>

                  {!notification.read_at && (
                    <button
                      type="button"
                      className="button button-outline"
                      disabled={mutating}
                      aria-label={
                        `Mark notification ${
                          notification.id
                        } as read`
                      }
                      onClick={() =>
                        void markRead(notification.id)
                      }
                    >
                      Mark as Read
                    </button>
                  )}
                </article>
              ))}
            </div>
          )}

          <div className="notifications-pagination">
            <button
              type="button"
              className="button button-outline"
              disabled={page === 0 || mutating}
              onClick={() =>
                setPage((value) => value - 1)
              }
            >
              Previous
            </button>

            <span>Page {page + 1}</span>

            <button
              type="button"
              className="button button-outline"
              disabled={
                mutating ||
                (page + 1) * PAGE_SIZE >= data.total
              }
              onClick={() =>
                setPage((value) => value + 1)
              }
            >
              Next
            </button>
          </div>
        </>
      ) : null}
    </section>
  )
}
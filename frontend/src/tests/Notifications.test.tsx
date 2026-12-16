// @vitest-environment jsdom

import {
  afterEach,
  beforeEach,
  describe,
  expect,
  it,
  vi,
} from 'vitest'

import {
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
} from '@testing-library/react'

import '@testing-library/jest-dom/vitest'

import { MemoryRouter } from 'react-router-dom'

import NotificationsPage from '../pages/NotificationsPage'

import NotificationBell from
  '../components/notifications/NotificationBell'

import {
  notificationService,
} from '../services/notificationService'

import type {
  Notification,
} from '../types/notification'

vi.mock('../services/notificationService', () => ({
  notificationService: {
    list: vi.fn(),
    unreadCount: vi.fn(),
    markRead: vi.fn(),
    markAllRead: vi.fn(),
  },
}))

const notification: Notification = {
  id: 1,
  complaint_id: 10,
  event_type: 'complaint_registered',
  title: 'Complaint registered',
  message: 'Your complaint was registered.',
  created_at: '2026-12-16T05:00:00Z',
  read_at: null,
}

beforeEach(() => {
  vi.resetAllMocks()

  vi.mocked(notificationService.list)
    .mockResolvedValue({
      items: [notification],
      total: 1,
    })

  vi.mocked(notificationService.unreadCount)
    .mockResolvedValue({
      unread_count: 3,
    })

  vi.mocked(notificationService.markRead)
    .mockResolvedValue({
      ...notification,
      read_at: '2026-12-16T06:00:00Z',
    })

  vi.mocked(notificationService.markAllRead)
    .mockResolvedValue({
      updated_count: 1,
    })
})

afterEach(cleanup)

describe('Notification interface', () => {
  it('displays notification history', async () => {
    render(<NotificationsPage />)

    expect(
      await screen.findByText('Complaint registered'),
    ).toBeInTheDocument()

    expect(
      screen.getByText(/·\s*Unread$/),
    ).toBeInTheDocument()
  })

  it('filters unread notifications', async () => {
    render(<NotificationsPage />)

    await screen.findByText(
      'Complaint registered',
    )

    fireEvent.click(
      screen.getByLabelText('Unread only'),
    )

    await waitFor(() => {
      expect(
        notificationService.list,
      ).toHaveBeenLastCalledWith(
        {
          skip: 0,
          limit: 20,
          unread_only: true,
        },
        expect.anything(),
      )
    })
  })

  it('marks an individual notification as read', async () => {
    render(<NotificationsPage />)

    const button = await screen.findByRole(
      'button',
      {
        name: 'Mark notification 1 as read',
      },
    )

    fireEvent.click(button)

    await waitFor(() => {
      expect(
        notificationService.markRead,
      ).toHaveBeenCalledWith(1)

      expect(
        notificationService.list,
      ).toHaveBeenCalledTimes(2)
    })
  })

  it('marks all notifications as read', async () => {
    render(<NotificationsPage />)

    await screen.findByText(
      'Complaint registered',
    )

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Mark All as Read',
      }),
    )

    await waitFor(() => {
      expect(
        notificationService.markAllRead,
      ).toHaveBeenCalledTimes(1)
    })
  })

  it('handles empty notification history', async () => {
    vi.mocked(notificationService.list)
      .mockResolvedValueOnce({
        items: [],
        total: 0,
      })

    render(<NotificationsPage />)

    expect(
      await screen.findByText(
        'No notifications available.',
      ),
    ).toBeInTheDocument()
  })

  it('recovers from notification request failure', async () => {
    vi.mocked(notificationService.list)
      .mockRejectedValueOnce(
        new Error('Notifications unavailable'),
      )

    render(<NotificationsPage />)

    expect(
      await screen.findByRole('alert'),
    ).toHaveTextContent(
      'Notifications unavailable',
    )

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Retry Notifications',
      }),
    )

    expect(
      await screen.findByText(
        'Complaint registered',
      ),
    ).toBeInTheDocument()
  })

  it('displays the notification bell unread count', async () => {
    render(
      <MemoryRouter>
        <NotificationBell />
      </MemoryRouter>,
    )

    expect(
      await screen.findByRole('link', {
        name: 'Notifications, 3 unread',
      }),
    ).toHaveAttribute(
      'href',
      '/notifications',
    )
  })

  it('caps the displayed unread badge', async () => {
    vi.mocked(notificationService.unreadCount)
      .mockResolvedValueOnce({
        unread_count: 150,
      })

    render(
      <MemoryRouter>
        <NotificationBell />
      </MemoryRouter>,
    )

    expect(
      await screen.findByText('99+'),
    ).toBeInTheDocument()
  })
})
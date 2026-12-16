// @vitest-environment jsdom

import {
  beforeEach,
  describe,
  expect,
  it,
  vi,
} from 'vitest'

import { apiRequest } from '../services/api'

import {
  notificationService,
} from '../services/notificationService'

vi.mock('../services/api', () => ({
  apiRequest: vi.fn(),
}))

beforeEach(() => {
  vi.mocked(apiRequest)
    .mockReset()
    .mockResolvedValue({})
})

describe('Notification service', () => {
  it('lists notifications with default pagination', async () => {
    await notificationService.list()

    expect(apiRequest).toHaveBeenCalledWith(
      '/notifications?skip=0&limit=20&unread_only=false',
      { signal: undefined },
    )
  })

  it('supports unread filtering', async () => {
    await notificationService.list({
      unread_only: true,
      skip: 20,
    })

    expect(apiRequest).toHaveBeenCalledWith(
      '/notifications?skip=20&limit=20&unread_only=true',
      { signal: undefined },
    )
  })

  it('requests unread count', async () => {
    await notificationService.unreadCount()

    expect(apiRequest).toHaveBeenCalledWith(
      '/notifications/unread-count',
      { signal: undefined },
    )
  })

  it('marks a notification as read', async () => {
    await notificationService.markRead(5)

    expect(apiRequest).toHaveBeenCalledWith(
      '/notifications/5/read',
      { method: 'PATCH' },
    )
  })

  it('marks all notifications as read', async () => {
    await notificationService.markAllRead()

    expect(apiRequest).toHaveBeenCalledWith(
      '/notifications/read-all',
      { method: 'PATCH' },
    )
  })

  it('propagates request failures', async () => {
    vi.mocked(apiRequest)
      .mockRejectedValueOnce(
        new Error('Unavailable'),
      )

    await expect(
      notificationService.list(),
    ).rejects.toThrow('Unavailable')
  })
})
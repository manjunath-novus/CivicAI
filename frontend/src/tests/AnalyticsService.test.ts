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
  analyticsService,
} from '../services/analyticsService'

import {
  recentDateRange,
  validateDateRange,
  formatResolutionHours,
} from '../types/analytics'

vi.mock('../services/api', () => ({
  apiRequest: vi.fn(),
}))

const range = {
  start_date: '2026-12-01',
  end_date: '2026-12-15',
}

const query =
  'start_date=2026-12-01&end_date=2026-12-15'

beforeEach(() => {
  vi.mocked(apiRequest)
    .mockReset()
    .mockResolvedValue({})
})

describe('Analytics API service', () => {
  it('requests overview statistics', async () => {
    await analyticsService.getOverview(range)

    expect(apiRequest).toHaveBeenCalledWith(
      `/admin/analytics/overview?${query}`,
      { signal: undefined },
    )
  })

  it('requests department statistics', async () => {
    await analyticsService.getDepartments(range)

    expect(apiRequest).toHaveBeenCalledWith(
      `/admin/analytics/departments?${query}`,
      { signal: undefined },
    )
  })

  it('requests monthly trends', async () => {
    await analyticsService.getTrends(
      range,
      'monthly',
    )

    expect(apiRequest).toHaveBeenCalledWith(
      `/admin/analytics/trends?${query}&granularity=monthly`,
      { signal: undefined },
    )
  })

  it('loads all three report endpoints', async () => {
    const controller =
      new AbortController()

    vi.mocked(apiRequest)
      .mockResolvedValueOnce({
        total_complaints: 5,
      })
      .mockResolvedValueOnce({
        departments: [],
      })
      .mockResolvedValueOnce({
        points: [],
      })

    const result =
      await analyticsService.getReport(
        range,
        'daily',
        controller.signal,
      )

    expect(apiRequest).toHaveBeenCalledTimes(3)

    expect(
      result.overview.total_complaints,
    ).toBe(5)

    expect(
      result.departments.departments,
    ).toEqual([])

    expect(
      result.trends.points,
    ).toEqual([])

    for (
      const [, options]
      of vi.mocked(apiRequest).mock.calls
    ) {
      expect(options?.signal).toBe(
        controller.signal,
      )
    }
  })

  it('rejects invalid reporting dates before requesting data', async () => {
    await expect(
      analyticsService.getReport(
        {
          start_date: '2026-12-15',
          end_date: '2026-12-01',
        },
        'daily',
      ),
    ).rejects.toThrow(
      'Start date must not be after end date.',
    )

    expect(apiRequest).not.toHaveBeenCalled()
  })

  it('propagates reporting request errors', async () => {
    vi.mocked(apiRequest)
      .mockRejectedValueOnce(
        new Error('Analytics unavailable.'),
      )

    await expect(
      analyticsService.getReport(
        range,
        'daily',
      ),
    ).rejects.toThrow(
      'Analytics unavailable.',
    )
  })
})

describe('Analytics date and display utilities', () => {
  it('calculates an inclusive UTC date range', () => {
    expect(
      recentDateRange(
        7,
        new Date('2026-12-15T23:30:00Z'),
      ),
    ).toEqual({
      start_date: '2026-12-09',
      end_date: '2026-12-15',
    })
  })

  it('accepts single-day and 366-day reports', () => {
    expect(
      validateDateRange({
        start_date: '2026-12-01',
        end_date: '2026-12-01',
      }),
    ).toBeNull()

    expect(
      validateDateRange({
        start_date: '2024-01-01',
        end_date: '2024-12-31',
      }),
    ).toBeNull()
  })

  it('rejects invalid calendar dates', () => {
    expect(
      validateDateRange({
        start_date: '2026-02-30',
        end_date: '2026-03-01',
      }),
    ).not.toBeNull()
  })

  it('rejects reports exceeding 366 days', () => {
    expect(
      validateDateRange({
        start_date: '2024-01-01',
        end_date: '2025-01-01',
      }),
    ).toBe(
      'Date range must not exceed 366 days.',
    )
  })

  it('preserves unavailable resolution durations', () => {
    expect(
      formatResolutionHours(null),
    ).toBe('N/A')

    expect(
      formatResolutionHours(36),
    ).toBe('36.0 h')

    expect(
      formatResolutionHours(0),
    ).toBe('0.0 h')
  })
})
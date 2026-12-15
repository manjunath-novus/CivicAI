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
  act,
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
  within,
} from '@testing-library/react'

import '@testing-library/jest-dom/vitest'

import AdminAnalytics from
  '../pages/admin/AdminAnalytics'

import AnalyticsFilters from
  '../components/analytics/AnalyticsFilters'

import ComplaintTrendChart from
  '../components/analytics/ComplaintTrendChart'

import DepartmentTable from
  '../components/analytics/DepartmentTable'

import {
  analyticsService,
} from '../services/analyticsService'

import {
  recentDateRange,
} from '../types/analytics'

import type {
  AnalyticsReport,
} from '../types/analytics'

vi.mock('../services/analyticsService', () => ({
  analyticsService: {
    getReport: vi.fn(),
  },
}))

const range = {
  start_date: '2026-12-01',
  end_date: '2026-12-05',
}

const report: AnalyticsReport = {
  overview: {
    date_range: range,

    total_complaints: 5,
    active_complaints: 2,

    pending_complaints: 1,
    assigned_complaints: 0,
    in_progress_complaints: 1,

    resolved_complaints: 1,
    closed_complaints: 1,
    rejected_complaints: 1,

    completed_complaints: 2,
    completion_rate: 40,

    average_resolution_hours: 36,
    resolution_sample_count: 2,

    by_status: [
      { name: 'pending', count: 1 },
      { name: 'assigned', count: 0 },
      { name: 'in_progress', count: 1 },
      { name: 'resolved', count: 1 },
      { name: 'closed', count: 1 },
      { name: 'rejected', count: 1 },
    ],

    by_category: [
      { name: 'pothole', count: 2 },
      { name: 'water_supply', count: 2 },
      { name: 'other', count: 1 },
    ],

    by_priority: [
      { name: 'low', count: 1 },
      { name: 'medium', count: 3 },
      { name: 'high', count: 1 },
      { name: 'critical', count: 0 },
    ],
  },

  departments: {
    date_range: range,

    departments: [
      {
        department_id: 1,
        department_name: 'Road Maintenance',
        total_complaints: 2,
        active_complaints: 1,
        completed_complaints: 1,
        rejected_complaints: 0,
        completion_rate: 50,
        average_resolution_hours: 24,
        resolution_sample_count: 1,
      },
      {
        department_id: 2,
        department_name: 'Water Supply',
        total_complaints: 2,
        active_complaints: 1,
        completed_complaints: 1,
        rejected_complaints: 0,
        completion_rate: 50,
        average_resolution_hours: 48,
        resolution_sample_count: 1,
      },
      {
        department_id: null,
        department_name: 'Unassigned department',
        total_complaints: 1,
        active_complaints: 0,
        completed_complaints: 0,
        rejected_complaints: 1,
        completion_rate: 0,
        average_resolution_hours: null,
        resolution_sample_count: 0,
      },
    ],
  },

  trends: {
    date_range: range,
    granularity: 'daily',
    total_complaints: 5,

    points: [
      { period: '2026-12-01', count: 2 },
      { period: '2026-12-02', count: 1 },
      { period: '2026-12-03', count: 1 },
      { period: '2026-12-04', count: 0 },
      { period: '2026-12-05', count: 1 },
    ],
  },
}

const emptyReport: AnalyticsReport = {
  overview: {
    ...report.overview,
    total_complaints: 0,
    active_complaints: 0,
    pending_complaints: 0,
    assigned_complaints: 0,
    in_progress_complaints: 0,
    resolved_complaints: 0,
    closed_complaints: 0,
    rejected_complaints: 0,
    completed_complaints: 0,
    completion_rate: 0,
    average_resolution_hours: null,
    resolution_sample_count: 0,

    by_status: report.overview.by_status.map(
      (item) => ({
        ...item,
        count: 0,
      }),
    ),

    by_category: report.overview.by_category.map(
      (item) => ({
        ...item,
        count: 0,
      }),
    ),

    by_priority: report.overview.by_priority.map(
      (item) => ({
        ...item,
        count: 0,
      }),
    ),
  },

  departments: {
    date_range: range,
    departments: [],
  },

  trends: {
    ...report.trends,
    total_complaints: 0,

    points: report.trends.points.map(
      (point) => ({
        ...point,
        count: 0,
      }),
    ),
  },
}

function deferredReport() {
  let resolve!: (
    value: AnalyticsReport,
  ) => void

  const promise =
    new Promise<AnalyticsReport>(
      (done) => {
        resolve = done
      },
    )

  return {
    promise,
    resolve,
  }
}

async function waitForReport() {
  await screen.findByRole('article', {
    name: 'Total Complaints',
  })
}

function getKpi(name: string) {
  return within(
    screen.getByRole('article', {
      name,
    }),
  )
}

beforeEach(() => {
  vi.mocked(analyticsService.getReport)
    .mockReset()
    .mockResolvedValue(report)
})

afterEach(() => {
  cleanup()
  vi.restoreAllMocks()
})

describe('Municipal analytics dashboard', () => {
  it('loads the default 30-day report', async () => {
    render(<AdminAnalytics />)

    await waitForReport()

    expect(
      analyticsService.getReport,
    ).toHaveBeenCalledWith(
      recentDateRange(30),
      'daily',
      expect.anything(),
    )
  })

  it('displays complaint overview metrics', async () => {
    render(<AdminAnalytics />)

    await waitForReport()

    expect(
      getKpi('Total Complaints')
        .getByText('5'),
    ).toBeInTheDocument()

    expect(
      getKpi('Completion Rate')
        .getByText('40.0%'),
    ).toBeInTheDocument()

    expect(
      getKpi('Average Resolution')
        .getByText('36.0 h'),
    ).toBeInTheDocument()

    expect(
      getKpi('Average Resolution')
        .getByText(
          'Based on 2 completed complaints',
        ),
    ).toBeInTheDocument()
  })

  it('displays zero-count distribution categories', async () => {
    render(<AdminAnalytics />)

    await waitForReport()

    const statusChart = within(
      screen.getByRole('region', {
        name: 'Status Distribution',
      }),
    )

    expect(
      statusChart.getByText('Assigned'),
    ).toBeInTheDocument()

    expect(
      statusChart.getByRole('img', {
        name: 'Assigned: 0 complaints, 0.0 percent',
      }),
    ).toBeInTheDocument()
  })

  it('applies the selected date range and granularity', async () => {
    render(<AdminAnalytics />)

    await waitForReport()

    fireEvent.change(
      screen.getByLabelText('Start Date'),
      {
        target: {
          value: '2026-12-01',
        },
      },
    )

    fireEvent.change(
      screen.getByLabelText('End Date'),
      {
        target: {
          value: '2026-12-05',
        },
      },
    )

    fireEvent.change(
      screen.getByLabelText(
        'Trend Granularity',
      ),
      {
        target: {
          value: 'monthly',
        },
      },
    )

    expect(
      analyticsService.getReport,
    ).toHaveBeenCalledTimes(1)

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Apply Filters',
      }),
    )

    await waitFor(() => {
      expect(
        analyticsService.getReport,
      ).toHaveBeenLastCalledWith(
        range,
        'monthly',
        expect.anything(),
      )
    })
  })

  it('applies quick date presets', async () => {
    render(<AdminAnalytics />)

    await waitForReport()

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Last 7 days',
      }),
    )

    await waitFor(() => {
      expect(
        analyticsService.getReport,
      ).toHaveBeenLastCalledWith(
        recentDateRange(7),
        'daily',
        expect.anything(),
      )
    })
  })

  it('rejects reversed date ranges', () => {
    const onApply = vi.fn()

    render(
      <AnalyticsFilters
        range={range}
        granularity="daily"
        onApply={onApply}
      />,
    )

    fireEvent.change(
      screen.getByLabelText('Start Date'),
      {
        target: {
          value: '2026-12-10',
        },
      },
    )

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Apply Filters',
      }),
    )

    expect(
      screen.getByRole('alert'),
    ).toHaveTextContent(
      'Start date must not be after end date.',
    )

    expect(onApply).not.toHaveBeenCalled()
  })

  it('handles empty reports without invented averages', async () => {
    vi.mocked(analyticsService.getReport)
      .mockResolvedValueOnce(emptyReport)

    render(<AdminAnalytics />)

    await waitForReport()

    expect(
      screen.getByText(
        /try selecting a different date range/i,
      ),
    ).toBeInTheDocument()

    expect(
      getKpi('Average Resolution')
        .getByText('N/A'),
    ).toBeInTheDocument()

    expect(
      getKpi('Completion Rate')
        .getByText('N/A'),
    ).toBeInTheDocument()

    expect(
      screen.getByText(
        'No department statistics available.',
      ),
    ).toBeInTheDocument()
  })

  it('recovers from reporting request failures', async () => {
    vi.mocked(analyticsService.getReport)
      .mockRejectedValueOnce(
        new Error('Analytics unavailable.'),
      )

    render(<AdminAnalytics />)

    expect(
      await screen.findByRole('alert'),
    ).toHaveTextContent(
      'Analytics unavailable.',
    )

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Retry Report',
      }),
    )

    await waitForReport()

    expect(
      analyticsService.getReport,
    ).toHaveBeenCalledTimes(2)
  })

  it('refreshes the current report', async () => {
    render(<AdminAnalytics />)

    await waitForReport()

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Refresh Report',
      }),
    )

    await waitForReport()

    expect(
      analyticsService.getReport,
    ).toHaveBeenCalledTimes(2)
  })

  it('cancels outdated requests and ignores late responses', async () => {
    const pending = deferredReport()

    vi.mocked(analyticsService.getReport)
      .mockReturnValueOnce(pending.promise)

    render(<AdminAnalytics />)

    expect(
      screen.getByRole('status'),
    ).toHaveTextContent(
      'Loading municipal analytics...',
    )

    const oldSignal = vi.mocked(
      analyticsService.getReport,
    ).mock.calls[0][2]

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Last 7 days',
      }),
    )

    await waitForReport()

    expect(oldSignal?.aborted).toBe(true)

    await act(async () => {
      pending.resolve(emptyReport)
    })

    expect(
      getKpi('Total Complaints')
        .getByText('5'),
    ).toBeInTheDocument()
  })

  it('aborts pending requests when unmounted', async () => {
    const pending = deferredReport()

    vi.mocked(analyticsService.getReport)
      .mockReturnValueOnce(pending.promise)

    const { unmount } =
      render(<AdminAnalytics />)

    const signal = vi.mocked(
      analyticsService.getReport,
    ).mock.calls[0][2]

    unmount()

    expect(signal?.aborted).toBe(true)

    await act(async () => {
      pending.resolve(report)
    })
  })
})

describe('Analytics reporting components', () => {
  it('includes unassigned departments and supports sorting', () => {
    render(
      <DepartmentTable
        departments={
          report.departments.departments
        }
      />,
    )

    expect(
      screen.getByRole('rowheader', {
        name: 'Unassigned department',
      }),
    ).toBeInTheDocument()

    fireEvent.change(
      screen.getByLabelText(
        'Sort Departments',
      ),
      {
        target: {
          value: 'department_name',
        },
      },
    )

    expect(
      screen.getAllByRole('rowheader').map(
        (cell) => cell.textContent,
      ),
    ).toEqual([
      'Road Maintenance',
      'Unassigned department',
      'Water Supply',
    ])
  })

  it('allows inspecting zero-count trend periods', () => {
    render(
      <ComplaintTrendChart
        trends={report.trends}
      />,
    )

    expect(
      screen.getByRole('img', {
        name: 'daily complaint registration line chart',
      }),
    ).toBeInTheDocument()

    fireEvent.change(
      screen.getByLabelText(
        'Inspect reporting period',
      ),
      {
        target: {
          value: '3',
        },
      },
    )

    expect(
      screen.getByRole('status'),
    ).toHaveTextContent(
      '2026-12-04: 0 complaints',
    )
  })
})
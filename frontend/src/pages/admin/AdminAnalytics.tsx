import {
  useEffect,
  useState,
} from 'react'

import {
  ChartNoAxesCombined,
  RefreshCw,
  LoaderCircle,
} from 'lucide-react'

import AnalyticsFilters from
  '../../components/analytics/AnalyticsFilters'

import AnalyticsKpis from
  '../../components/analytics/AnalyticsKpis'

import DistributionChart from
  '../../components/analytics/DistributionChart'

import ComplaintTrendChart from
  '../../components/analytics/ComplaintTrendChart'

import DepartmentTable from
  '../../components/analytics/DepartmentTable'

import {
  analyticsService,
} from '../../services/analyticsService'

import {
  recentDateRange,
} from '../../types/analytics'

import type {
  AnalyticsDateRange,
  AnalyticsReport,
  TrendGranularity,
} from '../../types/analytics'

interface ReportSelection {
  range: AnalyticsDateRange
  granularity: TrendGranularity
  revision: number
}

interface ReportState {
  revision: number
  report: AnalyticsReport | null
  error: string
}

export default function AdminAnalytics() {
  const [selection, setSelection] =
    useState<ReportSelection>(() => ({
      range: recentDateRange(30),
      granularity: 'daily',
      revision: 0,
    }))

  const [state, setState] =
    useState<ReportState | null>(null)

  const {
    range,
    granularity,
    revision,
  } = selection

  useEffect(() => {
    const controller =
      new AbortController()

    analyticsService.getReport(
      range,
      granularity,
      controller.signal,
    )
      .then((result) => {
        if (controller.signal.aborted) {
          return
        }

        setState({
          revision,
          report: result,
          error: '',
        })
      })
      .catch((err: unknown) => {
        if (controller.signal.aborted) {
          return
        }

        setState({
          revision,
          report: null,
          error:
            err instanceof Error
              ? err.message
              : 'Unable to load municipal analytics.',
        })

        // Cancel any other reporting requests
        // that are still outstanding.
        controller.abort()
      })

    return () => {
      controller.abort()
    }
  }, [
    range,
    granularity,
    revision,
  ])

  function applyFilters(
    nextRange: AnalyticsDateRange,
    nextGranularity: TrendGranularity,
  ) {
    setSelection((previous) => ({
      range: nextRange,
      granularity: nextGranularity,
      revision: previous.revision + 1,
    }))
  }

  function refreshReport() {
    setSelection((previous) => ({
      ...previous,
      revision: previous.revision + 1,
    }))
  }

  const currentState =
    state?.revision === revision
      ? state
      : null

  const loading = currentState === null

  const report = currentState?.report

  const error = currentState?.error

  return (
    <section className="analytics-page">
      <header className="analytics-page-header">
        <div className="analytics-page-icon">
          <ChartNoAxesCombined size={30} />
        </div>

        <div className="analytics-page-intro">
          <h1>Municipal Analytics</h1>

          <p>
            Monitor complaint volumes, department
            workloads and resolution performance.
          </p>
        </div>

        <button
          type="button"
          className="button button-outline"
          onClick={refreshReport}
          disabled={loading}
        >
          <RefreshCw size={17} />

          Refresh Report
        </button>
      </header>

      <AnalyticsFilters
        range={range}
        granularity={granularity}
        onApply={applyFilters}
      />

      <p className="analytics-report-period">
        Applied reporting period:
        {' '}
        <strong>{range.start_date}</strong>
        {' to '}
        <strong>{range.end_date}</strong>
        {' (UTC)'}
      </p>

      {loading ? (
        <div
          className="analytics-loading"
          role="status"
        >
          <LoaderCircle
            size={28}
            className="analytics-spinner"
          />

          <p>Loading municipal analytics...</p>
        </div>
      ) : error ? (
        <div
          className="analytics-error"
          role="alert"
        >
          <h2>Unable to load analytics</h2>

          <p>{error}</p>

          <button
            type="button"
            className="button button-outline"
            onClick={refreshReport}
          >
            Retry Report
          </button>
        </div>
      ) : report ? (
        <>
          {report.overview.total_complaints === 0 && (
            <div className="analytics-empty-banner">
              No complaints were registered
              in the selected reporting period.
              Try selecting a different date range.
            </div>
          )}

          <AnalyticsKpis
            overview={report.overview}
          />

          <ComplaintTrendChart
            key={revision}
            trends={report.trends}
          />

          <div className="analytics-distribution-grid">
            <DistributionChart
              title="Status Distribution"
              data={report.overview.by_status}
            />

            <DistributionChart
              title="Category Distribution"
              data={report.overview.by_category}
            />

            <DistributionChart
              title="Priority Distribution"
              data={report.overview.by_priority}
            />
          </div>

          <DepartmentTable
            departments={
              report.departments.departments
            }
          />

          <section
            className="analytics-metric-note"
            aria-label="Metric definitions"
          >
            <h2>Understanding These Metrics</h2>

            <p>
              Reports include complaints created
              within the selected UTC date range.
              Status and department metrics describe
              their current state.
            </p>

            <p>
              Completion means resolved or closed.
              Average resolution duration measures
              time from creation to recorded resolution,
              using completed complaints with
              valid timestamps.
            </p>

            <p>
              These statistics do not represent
              historical resolution events,
              guaranteed service deadlines or
              official municipal performance reports.
            </p>
          </section>
        </>
      ) : null}
    </section>
  )
}
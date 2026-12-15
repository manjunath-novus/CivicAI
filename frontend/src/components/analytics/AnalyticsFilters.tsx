import { useState } from 'react'

import type { FormEvent } from 'react'

import {
  CalendarDays,
  RefreshCw,
} from 'lucide-react'

import {
  recentDateRange,
  validateDateRange,
} from '../../types/analytics'

import type {
  AnalyticsDateRange,
  TrendGranularity,
} from '../../types/analytics'

interface AnalyticsFiltersProps {
  range: AnalyticsDateRange
  granularity: TrendGranularity
  onApply: (
    range: AnalyticsDateRange,
    granularity: TrendGranularity,
  ) => void
}

export default function AnalyticsFilters({
  range,
  granularity,
  onApply,
}: AnalyticsFiltersProps) {
  const [draft, setDraft] =
    useState<AnalyticsDateRange>(range)

  const [draftGranularity, setDraftGranularity] =
    useState<TrendGranularity>(granularity)

  const [error, setError] = useState('')

  function applyPreset(days: number) {
    const nextRange = recentDateRange(days)

    setDraft(nextRange)
    setError('')
    onApply(nextRange, draftGranularity)
  }

  function handleSubmit(
    event: FormEvent<HTMLFormElement>,
  ) {
    event.preventDefault()

    const validationError =
      validateDateRange(draft)

    if (validationError) {
      setError(validationError)
      return
    }

    setError('')
    onApply(draft, draftGranularity)
  }

  return (
    <form
      className="analytics-filters"
      onSubmit={handleSubmit}
      aria-label="Analytics filters"
    >
      <div className="analytics-panel-heading">
        <CalendarDays size={20} />

        <div>
          <h2>Reporting Period</h2>

          <p>
            Filter complaints by creation date in UTC.
          </p>
        </div>
      </div>

      <div className="analytics-presets">
        {[7, 30, 90].map((days) => (
          <button
            key={days}
            type="button"
            className="button button-outline"
            onClick={() => applyPreset(days)}
          >
            Last {days} days
          </button>
        ))}
      </div>

      {error && (
        <p role="alert" className="form-error">
          {error}
        </p>
      )}

      <div className="analytics-filter-grid">
        <label>
          Start Date

          <input
            type="date"
            required
            value={draft.start_date}
            onChange={(event) => {
              setDraft((previous) => ({
                ...previous,
                start_date: event.target.value,
              }))
              setError('')
            }}
          />
        </label>

        <label>
          End Date

          <input
            type="date"
            required
            value={draft.end_date}
            onChange={(event) => {
              setDraft((previous) => ({
                ...previous,
                end_date: event.target.value,
              }))
              setError('')
            }}
          />
        </label>

        <label>
          Trend Granularity

          <select
            value={draftGranularity}
            onChange={(event) => {
              setDraftGranularity(
                event.target.value as TrendGranularity,
              )
            }}
          >
            <option value="daily">Daily</option>
            <option value="monthly">Monthly</option>
          </select>
        </label>

        <button
          type="submit"
          className="button button-primary"
        >
          <RefreshCw size={17} />
          Apply Filters
        </button>
      </div>

      <small>
        Maximum reporting period: 366 days.
        Both boundary dates are included.
      </small>
    </form>
  )
}
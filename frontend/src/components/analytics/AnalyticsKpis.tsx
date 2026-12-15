import {
  ClipboardList,
  Clock,
  CircleCheck,
  CircleX,
  Percent,
  Timer,
} from 'lucide-react'

import {
  formatCount,
  formatRate,
  formatResolutionHours,
} from '../../types/analytics'

import type {
  AnalyticsOverview,
} from '../../types/analytics'

interface AnalyticsKpisProps {
  overview: AnalyticsOverview
}

export default function AnalyticsKpis({
  overview,
}: AnalyticsKpisProps) {
  const metrics = [
    {
      label: 'Total Complaints',
      value: formatCount(
        overview.total_complaints,
      ),
      icon: ClipboardList,
      tone: 'neutral',
      description: 'Registered in selected period',
    },
    {
      label: 'Active Complaints',
      value: formatCount(
        overview.active_complaints,
      ),
      icon: Clock,
      tone: 'warning',
      description: 'Pending, assigned or in progress',
    },
    {
      label: 'Completed Complaints',
      value: formatCount(
        overview.completed_complaints,
      ),
      icon: CircleCheck,
      tone: 'success',
      description: 'Resolved or closed',
    },
    {
      label: 'Rejected Complaints',
      value: formatCount(
        overview.rejected_complaints,
      ),
      icon: CircleX,
      tone: 'danger',
      description: 'Currently rejected',
    },
    {
      label: 'Completion Rate',
      value: overview.total_complaints === 0
        ? 'N/A'
        : formatRate(
            overview.completion_rate,
          ),
      icon: Percent,
      tone: 'success',
      description: 'Completed divided by total',
    },
    {
      label: 'Average Resolution',
      value: formatResolutionHours(
        overview.average_resolution_hours,
      ),
      icon: Timer,
      tone: 'neutral',
      description:
        `Based on ${formatCount(
          overview.resolution_sample_count,
        )} completed complaints`,
    },
  ]

  return (
    <section
      className="analytics-kpi-grid"
      aria-label="Complaint overview metrics"
    >
      {metrics.map((metric) => {
        const Icon = metric.icon

        return (
          <article
            key={metric.label}
            className={
              `analytics-kpi analytics-tone-${metric.tone}`
            }
            aria-label={metric.label}
          >
            <div className="analytics-kpi-heading">
              <h3>{metric.label}</h3>

              <span className="analytics-kpi-icon">
                <Icon size={21} />
              </span>
            </div>

            <strong className="analytics-kpi-value">
              {metric.value}
            </strong>

            <small>{metric.description}</small>
          </article>
        )
      })}
    </section>
  )
}
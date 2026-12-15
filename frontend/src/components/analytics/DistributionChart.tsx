import {
  formatCount,
  metricLabel,
  METRIC_COLORS,
} from '../../types/analytics'

import type {
  CountMetric,
} from '../../types/analytics'

interface DistributionChartProps {
  title: string
  data: CountMetric[]
}

export default function DistributionChart({
  title,
  data,
}: DistributionChartProps) {
  const total = data.reduce(
    (sum, item) => sum + item.count,
    0,
  )

  return (
    <section
      className="analytics-panel"
      aria-label={title}
    >
      <h2>{title}</h2>

      {total === 0 ? (
        <p className="analytics-empty">
          No complaints in this distribution.
        </p>
      ) : (
        <p className="analytics-panel-description">
          Share of {formatCount(total)} complaints
        </p>
      )}

      <div className="analytics-distribution">
        {data.map((item) => {
          const percentage =
            total > 0
              ? item.count / total * 100
              : 0

          return (
            <div
              key={item.name}
              className="analytics-distribution-row"
            >
              <div className="analytics-bar-label">
                <span>{metricLabel(item.name)}</span>

                <strong>
                  {formatCount(item.count)}
                  {' '}
                  <small>
                    ({percentage.toFixed(1)}%)
                  </small>
                </strong>
              </div>

              <div
                className="analytics-bar-track"
                role="img"
                aria-label={
                  `${metricLabel(item.name)}: ` +
                  `${item.count} complaints, ` +
                  `${percentage.toFixed(1)} percent`
                }
              >
                <div
                  className="analytics-bar-fill"
                  style={{
                    width: `${percentage}%`,
                    backgroundColor:
                      METRIC_COLORS[item.name] ??
                      '#0d9488',
                  }}
                />
              </div>
            </div>
          )
        })}
      </div>
    </section>
  )
}
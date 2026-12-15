import { useState } from 'react'

import {
  formatCount,
} from '../../types/analytics'

import type {
  ComplaintTrends,
} from '../../types/analytics'

interface ComplaintTrendChartProps {
  trends: ComplaintTrends
}

const WIDTH = 720
const HEIGHT = 250

const LEFT = 58
const RIGHT = 24
const TOP = 24
const BOTTOM = 40

const PLOT_WIDTH =
  WIDTH - LEFT - RIGHT

const PLOT_HEIGHT =
  HEIGHT - TOP - BOTTOM

export default function ComplaintTrendChart({
  trends,
}: ComplaintTrendChartProps) {
  const [selected, setSelected] =
    useState<number | null>(null)

  const points = trends.points

  const maxCount = Math.max(
    0,
    ...points.map((point) => point.count),
  )

  const tickStep = Math.max(
    1,
    Math.ceil(maxCount / 4),
  )

  const yMax = tickStep * 4

  const ticks = Array.from(
    { length: 5 },
    (_, index) => index * tickStep,
  )

  function x(index: number) {
    if (points.length <= 1) {
      return LEFT + PLOT_WIDTH / 2
    }

    return (
      LEFT +
      index / (points.length - 1) *
        PLOT_WIDTH
    )
  }

  function y(count: number) {
    return (
      TOP +
      PLOT_HEIGHT -
      count / yMax * PLOT_HEIGHT
    )
  }

  const path = points.map(
    (point, index) => (
      `${index === 0 ? 'M' : 'L'} ` +
      `${x(index)} ${y(point.count)}`
    ),
  ).join(' ')

  const labelIndices = new Set<number>()

  const labelCount = Math.min(
    points.length,
    6,
  )

  for (
    let index = 0;
    index < labelCount;
    index += 1
  ) {
    labelIndices.add(
      labelCount === 1
        ? 0
        : Math.round(
            index *
            (points.length - 1) /
            (labelCount - 1),
          ),
    )
  }

  const selectedPoint =
    selected === null
      ? undefined
      : points[selected]

  const isEmpty = points.length === 0

  return (
    <section
      className="analytics-panel analytics-trend-panel"
      aria-label="Complaint registration trends"
    >
      <h2>Complaint Registration Trends</h2>

      <p className="analytics-panel-description">
        {formatCount(trends.total_complaints)}
        {' '}registered complaints
        {' · '}
        {trends.granularity === 'daily'
          ? 'Daily'
          : 'Monthly'}
        {' '}counts in UTC
      </p>

      {isEmpty ? (
        <p className="analytics-empty">
          No trend data available.
        </p>
      ) : (
        <>
          {trends.total_complaints === 0 && (
            <p className="analytics-empty">
              No complaints were registered
              during this period.
            </p>
          )}

          <div className="analytics-chart-scroll">
            <svg
              viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
              className="analytics-trend-svg"
              role="img"
              aria-label={
                `${trends.granularity} complaint ` +
                'registration line chart'
              }
            >
              {ticks.map((tick) => (
                <g key={tick}>
                  <line
                    x1={LEFT}
                    y1={y(tick)}
                    x2={WIDTH - RIGHT}
                    y2={y(tick)}
                    stroke="#e2e8f0"
                    strokeDasharray="4 4"
                  />

                  <text
                    x={LEFT - 10}
                    y={y(tick) + 4}
                    textAnchor="end"
                    fontSize="11"
                    fill="#64748b"
                  >
                    {tick}
                  </text>
                </g>
              ))}

              <line
                x1={LEFT}
                y1={y(0)}
                x2={WIDTH - RIGHT}
                y2={y(0)}
                stroke="#94a3b8"
              />

              <path
                d={path}
                fill="none"
                stroke="#0d9488"
                strokeWidth="2.5"
                strokeLinejoin="round"
                strokeLinecap="round"
              />

              {points.map((point, index) => (
                <g key={point.period}>
                  {(points.length <= 40 ||
                    selected === index) && (
                    <circle
                      cx={x(index)}
                      cy={y(point.count)}
                      r={
                        selected === index
                          ? 5
                          : 3
                      }
                      fill="#0f766e"
                    >
                      <title>
                        {point.period}: {point.count}
                      </title>
                    </circle>
                  )}

                  {labelIndices.has(index) && (
                    <text
                      x={x(index)}
                      y={HEIGHT - 14}
                      fontSize="10"
                      textAnchor="middle"
                      fill="#64748b"
                    >
                      {trends.granularity === 'daily'
                        ? point.period.slice(5)
                        : point.period}
                    </text>
                  )}
                </g>
              ))}
            </svg>
          </div>

          <div className="analytics-trend-inspector">
            <label>
              Inspect reporting period

              <select
                value={
                  selected === null
                    ? ''
                    : String(selected)
                }
                onChange={(event) => {
                  setSelected(
                    event.target.value === ''
                      ? null
                      : Number(event.target.value),
                  )
                }}
              >
                <option value="">
                  Select a period
                </option>

                {points.map((point, index) => (
                  <option
                    key={point.period}
                    value={index}
                  >
                    {point.period}
                  </option>
                ))}
              </select>
            </label>

            {selectedPoint && (
              <p role="status">
                {selectedPoint.period}:
                {' '}
                <strong>
                  {formatCount(
                    selectedPoint.count,
                  )} complaints
                </strong>
              </p>
            )}
          </div>

          <details className="analytics-trend-data">
            <summary>View exact trend data</summary>

            <div className="analytics-table-scroll">
              <table>
                <thead>
                  <tr>
                    <th scope="col">Period</th>
                    <th scope="col">Complaints</th>
                  </tr>
                </thead>

                <tbody>
                  {points.map((point) => (
                    <tr key={point.period}>
                      <td>{point.period}</td>

                      <td>
                        {formatCount(point.count)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </details>
        </>
      )}
    </section>
  )
}
import { useState } from 'react'

import {
  formatCount,
  formatRate,
  formatResolutionHours,
} from '../../types/analytics'

import type {
  DepartmentMetric,
} from '../../types/analytics'

type SortField =
  | 'total_complaints'
  | 'active_complaints'
  | 'completed_complaints'
  | 'completion_rate'
  | 'department_name'

interface DepartmentTableProps {
  departments: DepartmentMetric[]
}

export default function DepartmentTable({
  departments,
}: DepartmentTableProps) {
  const [sortField, setSortField] =
    useState<SortField>('total_complaints')

  const sorted = [...departments].sort(
    (first, second) => {
      if (sortField === 'department_name') {
        return first.department_name.localeCompare(
          second.department_name,
        )
      }

      return (
        second[sortField] - first[sortField] ||
        first.department_name.localeCompare(
          second.department_name,
        )
      )
    },
  )

  return (
    <section
      className="analytics-panel"
      aria-label="Department performance"
    >
      <div className="analytics-table-heading">
        <div>
          <h2>Department Performance</h2>

          <p className="analytics-panel-description">
            Current department ownership
            of complaints in the selected period.
          </p>
        </div>

        <label>
          Sort Departments

          <select
            value={sortField}
            onChange={(event) => {
              setSortField(
                event.target.value as SortField,
              )
            }}
          >
            <option value="total_complaints">
              Total workload
            </option>

            <option value="active_complaints">
              Active workload
            </option>

            <option value="completed_complaints">
              Completed complaints
            </option>

            <option value="completion_rate">
              Completion rate
            </option>

            <option value="department_name">
              Department name
            </option>
          </select>
        </label>
      </div>

      {sorted.length === 0 ? (
        <p className="analytics-empty">
          No department statistics available.
        </p>
      ) : (
        <div className="analytics-table-scroll">
          <table>
            <thead>
              <tr>
                <th scope="col">Department</th>
                <th scope="col">Total</th>
                <th scope="col">Active</th>
                <th scope="col">Completed</th>
                <th scope="col">Rejected</th>
                <th scope="col">Completion Rate</th>
                <th scope="col">Avg. Resolution</th>
                <th scope="col">Samples</th>
              </tr>
            </thead>

            <tbody>
              {sorted.map((department) => (
                <tr
                  key={
                    department.department_id ??
                    'unassigned'
                  }
                >
                  <th scope="row">
                    {department.department_name}
                  </th>

                  <td>
                    {formatCount(
                      department.total_complaints,
                    )}
                  </td>

                  <td>
                    {formatCount(
                      department.active_complaints,
                    )}
                  </td>

                  <td>
                    {formatCount(
                      department.completed_complaints,
                    )}
                  </td>

                  <td>
                    {formatCount(
                      department.rejected_complaints,
                    )}
                  </td>

                  <td>
                    <strong
                      className="analytics-rate-value"
                    >
                      {department.total_complaints === 0
                        ? 'N/A'
                        : formatRate(
                            department.completion_rate,
                          )}
                    </strong>
                  </td>

                  <td>
                    {formatResolutionHours(
                      department.average_resolution_hours,
                    )}
                  </td>

                  <td>
                    {formatCount(
                      department.resolution_sample_count,
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <p className="analytics-footnote">
        Departments without complaints in this
        period are omitted. Completion rates
        are not measures of SLA compliance
        or individual officer productivity.
      </p>
    </section>
  )
}
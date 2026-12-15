import { apiRequest } from './api'

import {
  validateDateRange,
} from '../types/analytics'

import type {
  AnalyticsDateRange,
  AnalyticsOverview,
  AnalyticsReport,
  DepartmentAnalytics,
  ComplaintTrends,
  TrendGranularity,
} from '../types/analytics'

const BASE_PATH = '/admin/analytics'

function buildQuery(
  range: AnalyticsDateRange,
  granularity?: TrendGranularity,
): string {
  const error = validateDateRange(range)

  if (error) {
    throw new Error(error)
  }

  const params = new URLSearchParams({
    start_date: range.start_date,
    end_date: range.end_date,
  })

  if (granularity) {
    params.set(
      'granularity',
      granularity,
    )
  }

  return params.toString()
}

async function getOverview(
  range: AnalyticsDateRange,
  signal?: AbortSignal,
): Promise<AnalyticsOverview> {
  return apiRequest<AnalyticsOverview>(
    `${BASE_PATH}/overview?${buildQuery(range)}`,
    { signal },
  )
}

async function getDepartments(
  range: AnalyticsDateRange,
  signal?: AbortSignal,
): Promise<DepartmentAnalytics> {
  return apiRequest<DepartmentAnalytics>(
    `${BASE_PATH}/departments?${buildQuery(range)}`,
    { signal },
  )
}

async function getTrends(
  range: AnalyticsDateRange,
  granularity: TrendGranularity,
  signal?: AbortSignal,
): Promise<ComplaintTrends> {
  return apiRequest<ComplaintTrends>(
    `${BASE_PATH}/trends?${buildQuery(range, granularity)}`,
    { signal },
  )
}

async function getReport(
  range: AnalyticsDateRange,
  granularity: TrendGranularity,
  signal?: AbortSignal,
): Promise<AnalyticsReport> {
  const error = validateDateRange(range)

  if (error) {
    throw new Error(error)
  }

  const [
    overview,
    departments,
    trends,
  ] = await Promise.all([
    getOverview(range, signal),
    getDepartments(range, signal),
    getTrends(range, granularity, signal),
  ])

  return {
    overview,
    departments,
    trends,
  }
}

export const analyticsService = {
  getOverview,
  getDepartments,
  getTrends,
  getReport,
}
import { apiRequest } from './api'

import type {
  Complaint,
  ComplaintList,
  ComplaintHistory,
  ComplaintFilters,
} from '../types/complaint'

export type OfficerStatusUpdate =
  | 'in_progress'
  | 'resolved'

export type OfficerDashboardData =
  Record<string, unknown>

const BASE_PATH = '/officers'

export const officerService = {
  getDashboard(
    signal?: AbortSignal,
  ): Promise<OfficerDashboardData> {
    return apiRequest<OfficerDashboardData>(
      `${BASE_PATH}/dashboard`,
      { signal },
    )
  },

  list(
    filters: ComplaintFilters = {},
    signal?: AbortSignal,
  ): Promise<ComplaintList> {
    const params = new URLSearchParams()

    for (const [key, value] of Object.entries(filters)) {
      if (
        value !== undefined &&
        value !== null &&
        value !== ''
      ) {
        params.set(key, String(value))
      }
    }

    const query = params.toString()

    return apiRequest<ComplaintList>(
      `${BASE_PATH}/complaints${query ? `?${query}` : ''}`,
      { signal },
    )
  },

  getById(
    id: number,
    signal?: AbortSignal,
  ): Promise<Complaint> {
    return apiRequest<Complaint>(
      `${BASE_PATH}/complaints/${id}`,
      { signal },
    )
  },

  getHistory(
    id: number,
    signal?: AbortSignal,
  ): Promise<ComplaintHistory[]> {
    return apiRequest<ComplaintHistory[]>(
      `${BASE_PATH}/complaints/${id}/history`,
      { signal },
    )
  },

  updateStatus(
    id: number,
    status: OfficerStatusUpdate,
  ): Promise<Complaint> {
    return apiRequest<Complaint>(
      `${BASE_PATH}/complaints/${id}/status`,
      {
        method: 'PATCH',
        body: JSON.stringify({ status }),
      },
    )
  },
}
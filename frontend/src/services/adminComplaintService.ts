import { apiRequest } from './api'

import type {
  Complaint,
  ComplaintList,
  ComplaintHistory,
  ComplaintPriority,
  ComplaintStatus,
} from '../types/complaint'

import type {
  AdminComplaintFilters,
  ComplaintAssignment,
  ComplaintPriorityUpdate,
  ComplaintStatusUpdate,
} from '../types/adminComplaint'

const BASE_PATH = '/admin/complaints'

export const adminComplaintService = {
  list(
    filters: AdminComplaintFilters = {},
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
      `${BASE_PATH}${query ? `?${query}` : ''}`,
      { signal },
    )
  },

  getById(
    id: number,
    signal?: AbortSignal,
  ): Promise<Complaint> {
    return apiRequest<Complaint>(
      `${BASE_PATH}/${id}`,
      { signal },
    )
  },

  getHistory(
    id: number,
    signal?: AbortSignal,
  ): Promise<ComplaintHistory[]> {
    return apiRequest<ComplaintHistory[]>(
      `${BASE_PATH}/${id}/history`,
      { signal },
    )
  },

  assignOfficer(
    id: number,
    officerId: number,
  ): Promise<Complaint> {
    const data: ComplaintAssignment = {
      officer_id: officerId,
    }

    return apiRequest<Complaint>(
      `${BASE_PATH}/${id}/assign`,
      {
        method: 'PATCH',
        body: JSON.stringify(data),
      },
    )
  },

  updatePriority(
    id: number,
    priority: ComplaintPriority,
  ): Promise<Complaint> {
    const data: ComplaintPriorityUpdate = {
      priority,
    }

    return apiRequest<Complaint>(
      `${BASE_PATH}/${id}/priority`,
      {
        method: 'PATCH',
        body: JSON.stringify(data),
      },
    )
  },

  updateStatus(
    id: number,
    status: ComplaintStatus,
  ): Promise<Complaint> {
    const data: ComplaintStatusUpdate = {
      status,
    }

    return apiRequest<Complaint>(
      `${BASE_PATH}/${id}/status`,
      {
        method: 'PATCH',
        body: JSON.stringify(data),
      },
    )
  },
}
import { apiRequest } from './api'

import type {
  Complaint,
  ComplaintCreate,
  ComplaintFilters,
  ComplaintList,
  ComplaintHistory,
  ComplaintStatus,
} from '../types/complaint'

export const complaintService = {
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
      `/complaints${query ? `?${query}` : ''}`,
      { signal },
    )
  },

  create(data: ComplaintCreate): Promise<Complaint> {
    return apiRequest<Complaint>('/complaints', {
      method: 'POST',
      body: JSON.stringify(data),
    })
  },

  getById(
    id: number,
    signal?: AbortSignal,
  ): Promise<Complaint> {
    return apiRequest<Complaint>(
      `/complaints/${id}`,
      { signal },
    )
  },

  getByReference(
    reference: string,
  ): Promise<Complaint> {
    return apiRequest<Complaint>(
      `/complaints/reference/${encodeURIComponent(
        reference.trim().toUpperCase(),
      )}`,
    )
  },

  getHistory(
    id: number,
    signal?: AbortSignal,
  ): Promise<ComplaintHistory[]> {
    return apiRequest<ComplaintHistory[]>(
      `/complaints/${id}/history`,
      { signal },
    )
  },

  updateStatus(
    id: number,
    status: ComplaintStatus,
  ): Promise<Complaint> {
    return apiRequest<Complaint>(
      `/complaints/${id}/status`,
      {
        method: 'PATCH',
        body: JSON.stringify({ status }),
      },
    )
  },
}
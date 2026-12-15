import {
  apiRequest,
  tokenStorage,
  AUTH_EXPIRED_EVENT,
} from './api'

import type {
  AttachmentKind,
  AttachmentFilters,
  ComplaintAttachment,
} from '../types/attachment'

const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL ||
  'http://localhost:8000/api/v1'
).replace(/\/+$/, '')

function attachmentEndpoint(
  complaintId: number,
): string {
  return (
    `/complaints/${complaintId}/attachments`
  )
}

async function readError(
  response: Response,
): Promise<string> {
  try {
    const data = await response.json()

    if (typeof data?.error?.message === 'string') {
      return data.error.message
    }

    if (typeof data?.detail === 'string') {
      return data.detail
    }
  } catch {
    // The error response may not contain JSON.
  }

  return (
    `Attachment request failed (${response.status}).`
  )
}

async function authenticatedRequest(
  path: string,
  options: RequestInit = {},
): Promise<Response> {
  const token = tokenStorage.get()

  if (!token) {
    throw new Error(
      'Please sign in to access attachments.',
    )
  }

  const headers = new Headers(
    options.headers,
  )

  headers.set(
    'Authorization',
    `Bearer ${token}`,
  )

  const response = await fetch(
    `${API_BASE_URL}${path}`,
    {
      ...options,
      headers,
      cache: 'no-store',
    },
  )

  if (
    response.status === 401 &&
    tokenStorage.get() === token
  ) {
    tokenStorage.clear()

    window.dispatchEvent(
      new Event(AUTH_EXPIRED_EVENT),
    )
  }

  if (!response.ok) {
    throw new Error(
      await readError(response),
    )
  }

  return response
}

export const attachmentService = {
  list(
    complaintId: number,
    filters: AttachmentFilters = {},
    signal?: AbortSignal,
  ): Promise<ComplaintAttachment[]> {
    const params = new URLSearchParams()

    if (filters.skip !== undefined) {
      params.set(
        'skip',
        String(filters.skip),
      )
    }

    if (filters.limit !== undefined) {
      params.set(
        'limit',
        String(filters.limit),
      )
    }

    const query = params.toString()

    return apiRequest<ComplaintAttachment[]>(
      `${attachmentEndpoint(complaintId)}${
        query ? `?${query}` : ''
      }`,
      { signal },
    )
  },

  async upload(
    complaintId: number,
    file: File,
    kind: AttachmentKind,
    signal?: AbortSignal,
  ): Promise<ComplaintAttachment> {
    const formData = new FormData()

    formData.append('file', file)
    formData.append('kind', kind)

    const response =
      await authenticatedRequest(
        attachmentEndpoint(complaintId),
        {
          method: 'POST',
          body: formData,
          signal,
        },
      )

    return response.json()
  },

  async download(
    complaintId: number,
    attachmentId: string,
    signal?: AbortSignal,
  ): Promise<Blob> {
    const response =
      await authenticatedRequest(
        `${attachmentEndpoint(complaintId)}/${
          encodeURIComponent(attachmentId)
        }`,
        {
          method: 'GET',
          signal,
        },
      )

    const blob = await response.blob()

    if (
      ![
        'image/jpeg',
        'image/png',
        'image/webp',
      ].includes(blob.type)
    ) {
      throw new Error(
        'Unexpected attachment image format.',
      )
    }

    return blob
  },
}
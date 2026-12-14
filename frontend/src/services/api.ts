const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL ||
  'http://localhost:8000/api/v1'
).replace(/\/+$/, '')

const TOKEN_KEY = 'civicai_access_token'

export const AUTH_EXPIRED_EVENT = 'civicai:auth-expired'

export class ApiError extends Error {
  readonly status: number

  constructor(message: string, status: number) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

export const tokenStorage = {
  get(): string | null {
    return sessionStorage.getItem(TOKEN_KEY)
  },

  set(token: string): void {
    sessionStorage.setItem(TOKEN_KEY, token)
  },

  clear(): void {
    sessionStorage.removeItem(TOKEN_KEY)
  },
}

interface ApiOptions extends RequestInit {
  authenticated?: boolean
}

export async function apiRequest<T>(
  path: string,
  options: ApiOptions = {},
): Promise<T> {
  const {
    authenticated = true,
    ...requestOptions
  } = options

  const headers = new Headers(requestOptions.headers)

  headers.set('Accept', 'application/json')

  if (
    requestOptions.body &&
    typeof requestOptions.body === 'string' &&
    !headers.has('Content-Type')
  ) {
    headers.set('Content-Type', 'application/json')
  }

  const requestToken = authenticated
    ? tokenStorage.get()
    : null

  if (requestToken) {
    headers.set(
      'Authorization',
      `Bearer ${requestToken}`,
    )
  }

  let response: Response

  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      ...requestOptions,
      headers,
    })
  } catch {
    throw new ApiError(
      'Unable to connect to CivicAI. Please try again.',
      0,
    )
  }

  const data = await response.json().catch(() => null)

  if (!response.ok) {
    if (
      response.status === 401 &&
      authenticated &&
      requestToken &&
      tokenStorage.get() === requestToken
    ) {
      tokenStorage.clear()

      window.dispatchEvent(
        new Event(AUTH_EXPIRED_EVENT),
      )
    }

    const message =
      data?.error?.message ||
      (typeof data?.detail === 'string'
        ? data.detail
        : null) ||
      `Request failed (${response.status}).`

    throw new ApiError(message, response.status)
  }

  return data as T
}
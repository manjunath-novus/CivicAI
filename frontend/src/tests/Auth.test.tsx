// @vitest-environment jsdom

import {
  afterEach,
  beforeEach,
  describe,
  expect,
  it,
  vi,
} from 'vitest'

import {
  render,
  screen,
  fireEvent,
  cleanup,
} from '@testing-library/react'

import '@testing-library/jest-dom/vitest'

import { MemoryRouter } from 'react-router-dom'

import AuthProvider from '../context/AuthProvider'
import App from '../App'

import {
  tokenStorage,
  apiRequest,
} from '../services/api'

const citizen = {
  id: 1,
  name: 'Test Citizen',
  email: 'citizen@example.com',
  phone: '9876543210',
  role: 'citizen',
  is_active: true,
  department_id: null,
  created_at: '2026-01-01T00:00:00Z',
}

const fetchMock = vi.fn<typeof fetch>()

function jsonResponse(data: unknown, status = 200) {
  return new Response(JSON.stringify(data), {
    status,
    headers: {
      'Content-Type': 'application/json',
    },
  })
}

function renderApp(path = '/') {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <AuthProvider>
        <App />
      </AuthProvider>
    </MemoryRouter>,
  )
}

function fillLogin() {
  fireEvent.change(
    screen.getByLabelText('Email address'),
    {
      target: { value: citizen.email },
    },
  )

  fireEvent.change(
    screen.getByLabelText('Password'),
    {
      target: { value: 'TestCitizen#2026' },
    },
  )
}

function submitLogin() {
  fireEvent.click(
    screen.getByRole('button', { name: 'Sign In' }),
  )
}

function fillRegistration(
  confirmation = 'TestCitizen#2026',
  phone = citizen.phone,
) {
  const fields = [
    ['Full name', citizen.name],
    ['Email address', citizen.email],
    ['Mobile number', phone],
    ['Password', 'TestCitizen#2026'],
    ['Confirm password', confirmation],
  ]

  for (const [label, value] of fields) {
    fireEvent.change(
      screen.getByLabelText(label, { exact: true }),
      { target: { value } },
    )
  }
}

beforeEach(() => {
  sessionStorage.clear()
  fetchMock.mockReset()

fetchMock.mockImplementation(async (input) => {
  const url = String(input)

  if (url.includes('/complaints')) {
    return jsonResponse({
      items: [],
      total: 0,
    })
  }

  throw new Error(`Unexpected API request: ${url}`)
})
  vi.stubGlobal('fetch', fetchMock)
})

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
  sessionStorage.clear()
})

describe('CivicAI authentication', () => {
  it('renders login fields', () => {
    renderApp('/login')

    expect(
      screen.getByLabelText('Email address'),
    ).toBeInTheDocument()

    expect(
      screen.getByLabelText('Password'),
    ).toHaveAttribute('type', 'password')
  })

  it('toggles password visibility', () => {
    renderApp('/login')

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Show password',
      }),
    )

    expect(
      screen.getByLabelText('Password'),
    ).toHaveAttribute('type', 'text')
  })

  it('logs in and loads the user profile', async () => {
    fetchMock
      .mockResolvedValueOnce(
        jsonResponse({
          access_token: 'test-token',
          token_type: 'bearer',
        }),
      )
      .mockResolvedValueOnce(jsonResponse(citizen))

    renderApp('/login')

    fillLogin()
    submitLogin()

    expect(
      await screen.findByRole('heading', {
        name: 'Welcome, Test Citizen',
      }),
    ).toBeInTheDocument()

    expect(tokenStorage.get()).toBe('test-token')

    expect(fetchMock.mock.calls.length).toBeGreaterThanOrEqual(2)

    const loginRequest = fetchMock.mock.calls[0][1]

    const body = new URLSearchParams(
      loginRequest?.body as string,
    )

    expect(body.get('username')).toBe(citizen.email)

    expect(
      new Headers(
        fetchMock.mock.calls[1][1]?.headers,
      ).get('Authorization'),
    ).toBe('Bearer test-token')
  })

  it('displays invalid credential errors', async () => {
    fetchMock.mockResolvedValueOnce(
      jsonResponse(
        {
          error: {
            message: 'Invalid email or password.',
          },
        },
        401,
      ),
    )

    renderApp('/login')
    fillLogin()
    submitLogin()

    expect(
      await screen.findByRole('alert'),
    ).toHaveTextContent('Invalid email or password.')

    expect(tokenStorage.get()).toBeNull()
  })

  it('handles network failures', async () => {
    fetchMock.mockRejectedValueOnce(
      new TypeError('Network error'),
    )

    renderApp('/login')
    fillLogin()
    submitLogin()

    expect(
      await screen.findByRole('alert'),
    ).toHaveTextContent('Unable to connect to CivicAI')
  })

  it('redirects anonymous dashboard visitors', () => {
    renderApp('/dashboard')

    expect(
      screen.getByRole('heading', { name: 'Sign In' }),
    ).toBeInTheDocument()
  })

  it('restores an authenticated session', async () => {
    tokenStorage.set('existing-token')

    fetchMock.mockResolvedValueOnce(
      jsonResponse(citizen),
    )

    renderApp('/dashboard')

    expect(
      await screen.findByRole('heading', {
        name: 'Welcome, Test Citizen',
      }),
    ).toBeInTheDocument()
  })

  it('clears rejected sessions', async () => {
    tokenStorage.set('expired-token')

    fetchMock.mockResolvedValueOnce(
      jsonResponse(
        {
          error: {
            message: 'Invalid or expired access token.',
          },
        },
        401,
      ),
    )

    renderApp('/dashboard')

    expect(
      await screen.findByRole('heading', {
        name: 'Sign In',
      }),
    ).toBeInTheDocument()

    expect(tokenStorage.get()).toBeNull()
  })

  it('signs out an authenticated citizen', async () => {
    tokenStorage.set('existing-token')

    fetchMock.mockResolvedValueOnce(
      jsonResponse(citizen),
    )

    renderApp('/dashboard')

    fireEvent.click(
      await screen.findByRole('button', {
        name: 'Sign Out',
      }),
    )

    expect(
      await screen.findByRole('heading', {
        name: 'Sign In',
      }),
    ).toBeInTheDocument()

    expect(tokenStorage.get()).toBeNull()
  })

  it('allows citizens to access complaints', async () => {
    tokenStorage.set('citizen-token')

    fetchMock.mockResolvedValueOnce(
      jsonResponse(citizen),
    )

    renderApp('/complaints')

    expect(
      await screen.findByRole('heading', {
        name: 'My Complaints',
      }),
    ).toBeInTheDocument()
  })

  it('redirects administrators from citizen routes', async () => {
    tokenStorage.set('admin-token')

    fetchMock.mockResolvedValueOnce(
      jsonResponse({
        ...citizen,
        role: 'admin',
      }),
    )

    renderApp('/complaints')

    expect(
      await screen.findByRole('heading', {
        name: 'Administrator Workspace',
      }),
    ).toBeInTheDocument()
  })

  it('redirects officers from citizen routes', async () => {
    tokenStorage.set('officer-token')

    fetchMock.mockResolvedValueOnce(
      jsonResponse({
        ...citizen,
        role: 'officer',
        department_id: 1,
      }),
    )

    renderApp('/chatbot')

    expect(
      await screen.findByRole('heading', {
        name: 'Municipal Officer Workspace',
      }),
    ).toBeInTheDocument()
  })

  it('registers a citizen and redirects to login', async () => {
    fetchMock.mockResolvedValueOnce(
      jsonResponse(citizen, 201),
    )

    renderApp('/register')

    fillRegistration()

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Create Account',
      }),
    )

    expect(
      await screen.findByRole('heading', {
        name: 'Sign In',
      }),
    ).toBeInTheDocument()

    const request = fetchMock.mock.calls[0][1]

    const body = JSON.parse(
      request?.body as string,
    )

    expect(body.email).toBe(citizen.email)
    expect(body).not.toHaveProperty('role')
    expect(body).not.toHaveProperty('confirmPassword')
  })

  it('rejects mismatched registration passwords', () => {
    renderApp('/register')

    fillRegistration('DifferentPassword#2026')

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Create Account',
      }),
    )

    expect(
      screen.getByRole('alert'),
    ).toHaveTextContent('Passwords do not match.')

    expect(fetchMock).not.toHaveBeenCalled()
  })

  it('clears a token when an authenticated API returns 401', async () => {
    tokenStorage.set('expired-token')

    fetchMock.mockResolvedValueOnce(
      jsonResponse({}, 401),
    )

    await expect(
      apiRequest('/complaints'),
    ).rejects.toThrow()

    expect(tokenStorage.get()).toBeNull()
  })
})
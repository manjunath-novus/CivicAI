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
  cleanup,
  render,
  screen,
  fireEvent,
  waitFor,
} from '@testing-library/react'

import '@testing-library/jest-dom/vitest'

import { MemoryRouter } from 'react-router-dom'

import App from '../App'
import AuthProvider from '../context/AuthProvider'

import {
  tokenStorage,
} from '../services/api'

import {
  officerService,
} from '../services/officerService'

import type {
  User,
} from '../types/auth'

import type {
  Complaint,
  ComplaintHistory,
} from '../types/complaint'

const officer: User = {
  id: 3,
  name: 'Test Officer',
  email: 'officer@example.com',
  phone: '9876543210',
  role: 'officer',
  is_active: true,
  department_id: 1,
  created_at: '2026-01-01T00:00:00Z',
}

const citizen: User = {
  ...officer,
  id: 2,
  name: 'Test Citizen',
  email: 'citizen@example.com',
  role: 'citizen',
  department_id: null,
}

const admin: User = {
  ...officer,
  id: 1,
  name: 'Test Administrator',
  email: 'admin@example.com',
  role: 'admin',
  department_id: null,
}

const complaint: Complaint = {
  id: 1,
  reference_id: 'CIV-2026-ABCDEF123456',
  title: 'Damaged road near junction',
  category: 'pothole',
  priority: 'high',
  status: 'assigned',
  citizen_id: 2,
  department_id: 1,
  officer_id: 3,
  description:
    'A large pothole is causing traffic difficulties.',
  address: 'Example Main Road, Bengaluru',
  latitude: null,
  longitude: null,
  created_at: '2026-01-01T00:00:00Z',
  updated_at: '2026-01-01T00:00:00Z',
  resolved_at: null,
}

const history: ComplaintHistory[] = [
  {
    id: 1,
    old_status: null,
    new_status: 'pending',
    changed_by: 2,
    remarks: 'Complaint registered',
    created_at: '2026-01-01T00:00:00Z',
  },
  {
    id: 2,
    old_status: 'pending',
    new_status: 'assigned',
    changed_by: 1,
    remarks: 'Officer assigned',
    created_at: '2026-01-01T01:00:00Z',
  },
]

const fetchMock = vi.fn<typeof fetch>()

function jsonResponse(
  data: unknown,
  status = 200,
) {
  return new Response(
    JSON.stringify(data),
    {
      status,
      headers: {
        'Content-Type': 'application/json',
      },
    },
  )
}

function renderApp(path: string) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <AuthProvider>
        <App />
      </AuthProvider>
    </MemoryRouter>,
  )
}

beforeEach(() => {
  sessionStorage.clear()

  tokenStorage.set('officer-token')

  fetchMock.mockReset()

  fetchMock.mockImplementation(async (input) => {
    const url = String(input)

    if (url.endsWith('/auth/me')) {
      return jsonResponse(officer)
    }

    if (url.includes('/complaints')) {
      return jsonResponse({
        items: [],
        total: 0,
      })
    }

    throw new Error(
      `Unexpected request: ${url}`,
    )
  })

  vi.stubGlobal('fetch', fetchMock)

  vi.spyOn(
    officerService,
    'getDashboard',
  ).mockResolvedValue({
    total_assigned: 5,
    assigned: 2,
    in_progress: 1,
    resolved: 2,
  })

  vi.spyOn(
    officerService,
    'list',
  ).mockResolvedValue({
    items: [complaint],
    total: 1,
  })

  vi.spyOn(
    officerService,
    'getById',
  ).mockResolvedValue(complaint)

  vi.spyOn(
    officerService,
    'getHistory',
  ).mockResolvedValue(history)

  vi.spyOn(
    officerService,
    'updateStatus',
  ).mockImplementation(
    async (_id, status) => ({
      ...complaint,
      status,
      resolved_at:
        status === 'resolved'
          ? '2026-01-02T00:00:00Z'
          : null,
    }),
  )
})

afterEach(() => {
  cleanup()
  vi.restoreAllMocks()
  vi.unstubAllGlobals()
  sessionStorage.clear()
})

vi.mock('../services/attachmentService', () => ({
  attachmentService: {
    list: vi.fn().mockResolvedValue([]),
    upload: vi.fn(),
    download: vi.fn(),
  },
}))

describe('Officer portal authorization', () => {
  it('redirects anonymous users to login', async () => {
    tokenStorage.clear()

    renderApp('/officer')

    expect(
      await screen.findByRole('heading', {
        name: 'Sign In',
      }),
    ).toBeInTheDocument()

    expect(
      officerService.getDashboard,
    ).not.toHaveBeenCalled()
  })

  it('denies citizen access to officer routes', async () => {
    fetchMock.mockResolvedValueOnce(
      jsonResponse(citizen),
    )

    renderApp('/officer/complaints')

    expect(
      await screen.findByRole('heading', {
        name: 'Welcome, Test Citizen',
      }),
    ).toBeInTheDocument()

    expect(
      officerService.list,
    ).not.toHaveBeenCalled()
  })

  it('denies administrator access to officer routes', async () => {
    fetchMock.mockResolvedValueOnce(
      jsonResponse(admin),
    )

    renderApp('/officer/complaints/1')

    expect(
      await screen.findByRole('heading', {
        name: 'Administrator Workspace',
      }),
    ).toBeInTheDocument()

    expect(
      officerService.getById,
    ).not.toHaveBeenCalled()
  })

  it('allows officer access to the portal', async () => {
    renderApp('/officer')

    expect(
      await screen.findByRole('heading', {
        name: 'Officer Dashboard',
      }),
    ).toBeInTheDocument()
  })
})

describe('Officer dashboard', () => {
  it('displays backend dashboard metrics', async () => {
    renderApp('/officer')

    const metric =
      await screen.findByText('Total Assigned')

    expect(
      metric.parentElement,
    ).toHaveTextContent('5')
  })

  it('handles dashboard loading errors', async () => {
    vi.mocked(
      officerService.getDashboard,
    ).mockRejectedValueOnce(
      new Error('Officer dashboard unavailable.'),
    )

    renderApp('/officer')

    expect(
      await screen.findByRole('alert'),
    ).toHaveTextContent(
      'Officer dashboard unavailable.',
    )
  })
})

describe('Officer assigned complaints', () => {
  it('displays assigned complaints', async () => {
    renderApp('/officer/complaints')

    expect(
      await screen.findByText(complaint.title),
    ).toBeInTheDocument()

    expect(
      screen.getByText(complaint.reference_id),
    ).toBeInTheDocument()
  })

  it('handles an empty assigned complaint list', async () => {
    vi.mocked(
      officerService.list,
    ).mockResolvedValueOnce({
      items: [],
      total: 0,
    })

    renderApp('/officer/complaints')

    expect(
      await screen.findByText(
        'No assigned complaints found',
      ),
    ).toBeInTheDocument()
  })

  it('filters complaints by status', async () => {
    renderApp('/officer/complaints')

    await screen.findByText(complaint.title)

    fireEvent.change(
      screen.getByLabelText('Filter by status'),
      {
        target: { value: 'in_progress' },
      },
    )

    await waitFor(() => {
      expect(
        officerService.list,
      ).toHaveBeenLastCalledWith(
        expect.objectContaining({
          status: 'in_progress',
          skip: 0,
        }),
        expect.anything(),
      )
    })
  })

  it('searches assigned complaints', async () => {
    renderApp('/officer/complaints')

    await screen.findByText(complaint.title)

    fireEvent.change(
      screen.getByLabelText('Search complaints'),
      {
        target: { value: 'pothole' },
      },
    )

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Search',
      }),
    )

    await waitFor(() => {
      expect(
        officerService.list,
      ).toHaveBeenLastCalledWith(
        expect.objectContaining({
          search: 'pothole',
        }),
        expect.anything(),
      )
    })
  })

  it('loads the next complaint page', async () => {
    vi.mocked(
      officerService.list,
    ).mockResolvedValue({
      items: [complaint],
      total: 25,
    })

    renderApp('/officer/complaints')

    await screen.findByText(complaint.title)

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Next',
      }),
    )

    await waitFor(() => {
      expect(
        officerService.list,
      ).toHaveBeenLastCalledWith(
        expect.objectContaining({
          skip: 10,
          limit: 10,
        }),
        expect.anything(),
      )
    })
  })
})

describe('Officer resolution workflow', () => {
  it('displays complaint details and history', async () => {
    renderApp('/officer/complaints/1')

    expect(
      await screen.findByText(
        complaint.description,
      ),
    ).toBeInTheDocument()

    expect(
      screen.getByText('Officer assigned'),
    ).toBeInTheDocument()
  })

  it('starts work on an assigned complaint', async () => {
    renderApp('/officer/complaints/1')

    fireEvent.click(
      await screen.findByRole('button', {
        name: 'Start Work',
      }),
    )

    expect(
      await screen.findByText(
        'Complaint work started successfully.',
      ),
    ).toBeInTheDocument()

    expect(
      officerService.updateStatus,
    ).toHaveBeenCalledWith(
      1,
      'in_progress',
    )

    expect(
      screen.getByRole('button', {
        name: 'Resolve Complaint',
      }),
    ).toBeInTheDocument()
  })

  it('requires confirmation before resolving a complaint', async () => {
    vi.mocked(
      officerService.getById,
    ).mockResolvedValueOnce({
      ...complaint,
      status: 'in_progress',
    })

    renderApp('/officer/complaints/1')

    fireEvent.click(
      await screen.findByRole('button', {
        name: 'Resolve Complaint',
      }),
    )

    expect(
      officerService.updateStatus,
    ).not.toHaveBeenCalled()

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Confirm Resolution',
      }),
    )

    expect(
      await screen.findByText(
        'Complaint resolved successfully.',
      ),
    ).toBeInTheDocument()

    expect(
      officerService.updateStatus,
    ).toHaveBeenCalledWith(
      1,
      'resolved',
    )
  })

  it('cancels resolution without mutating the complaint', async () => {
    vi.mocked(
      officerService.getById,
    ).mockResolvedValueOnce({
      ...complaint,
      status: 'in_progress',
    })

    renderApp('/officer/complaints/1')

    fireEvent.click(
      await screen.findByRole('button', {
        name: 'Resolve Complaint',
      }),
    )

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Cancel',
      }),
    )

    expect(
      officerService.updateStatus,
    ).not.toHaveBeenCalled()

    expect(
      screen.getByRole('button', {
        name: 'Resolve Complaint',
      }),
    ).toBeInTheDocument()
  })

  it('disables status actions for resolved complaints', async () => {
    vi.mocked(
      officerService.getById,
    ).mockResolvedValueOnce({
      ...complaint,
      status: 'resolved',
    })

    renderApp('/officer/complaints/1')

    await screen.findByText(
      complaint.description,
    )

    expect(
      screen.queryByRole('button', {
        name: 'Start Work',
      }),
    ).not.toBeInTheDocument()

    expect(
      screen.queryByRole('button', {
        name: 'Resolve Complaint',
      }),
    ).not.toBeInTheDocument()

    expect(
      screen.getByText(
        'No officer status actions are available for this complaint.',
      ),
    ).toBeInTheDocument()
  })

  it('requires a refresh after a failed status update', async () => {
    vi.mocked(
      officerService.updateStatus,
    ).mockRejectedValueOnce(
      new Error('Status update failed.'),
    )

    renderApp('/officer/complaints/1')

    fireEvent.click(
      await screen.findByRole('button', {
        name: 'Start Work',
      }),
    )

    expect(
      await screen.findByRole('alert'),
    ).toHaveTextContent(
      'Status update failed.',
    )

    expect(
      screen.getByRole('button', {
        name: 'Start Work',
      }),
    ).toBeDisabled()

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Refresh Complaint',
      }),
    )

    await waitFor(() => {
      expect(
        screen.getByRole('button', {
          name: 'Start Work',
        }),
      ).toBeEnabled()
    })

    expect(
      officerService.updateStatus,
    ).toHaveBeenCalledTimes(1)
  })

  it('rejects invalid complaint IDs', async () => {
    renderApp('/officer/complaints/invalid')

    expect(
      await screen.findByRole('heading', {
        name: 'Invalid complaint ID',
      }),
    ).toBeInTheDocument()

    expect(
      officerService.getById,
    ).not.toHaveBeenCalled()
  })
})
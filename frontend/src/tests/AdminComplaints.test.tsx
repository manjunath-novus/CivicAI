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
  fireEvent,
  render,
  screen,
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
  adminComplaintService,
} from '../services/adminComplaintService'

import {
  adminService,
} from '../services/adminService'

import type {
  Complaint,
  ComplaintHistory,
} from '../types/complaint'

import type {
  User,
} from '../types/auth'

const admin: User = {
  id: 1,
  name: 'Test Administrator',
  email: 'admin@example.com',
  phone: '9999999999',
  role: 'admin',
  is_active: true,
  department_id: null,
  created_at: '2026-01-01T00:00:00Z',
}

const citizen: User = {
  ...admin,
  id: 2,
  name: 'Test Citizen',
  email: 'citizen@example.com',
  role: 'citizen',
}

const officer: User = {
  ...admin,
  id: 3,
  name: 'Road Officer',
  email: 'road@example.com',
  role: 'officer',
  department_id: 1,
}

const otherOfficer: User = {
  ...officer,
  id: 4,
  name: 'Water Officer',
  email: 'water@example.com',
  department_id: 2,
}

const inactiveOfficer: User = {
  ...officer,
  id: 5,
  name: 'Inactive Officer',
  email: 'inactive@example.com',
  is_active: false,
}

const complaint: Complaint = {
  id: 1,
  reference_id: 'CIV-2026-ABCDEF123456',
  title: 'Damaged road near junction',
  category: 'pothole',
  priority: 'medium',
  status: 'pending',
  citizen_id: 2,
  department_id: 1,
  officer_id: null,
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

  tokenStorage.set('admin-token')

  fetchMock.mockReset()

  fetchMock.mockImplementation(async (input) => {
    const url = String(input)

    if (url.endsWith('/auth/me')) {
      return jsonResponse(admin)
    }

    if (url.includes('/complaints')) {
      return jsonResponse({
        items: [],
        total: 0,
      })
    }

    throw new Error(`Unexpected request: ${url}`)
  })

  vi.stubGlobal('fetch', fetchMock)

  vi.spyOn(
    adminComplaintService,
    'list',
  ).mockResolvedValue({
    items: [complaint],
    total: 1,
  })

  vi.spyOn(
    adminComplaintService,
    'getById',
  ).mockResolvedValue(complaint)

  vi.spyOn(
    adminComplaintService,
    'getHistory',
  ).mockResolvedValue(history)

  vi.spyOn(
    adminService,
    'getUsers',
  ).mockResolvedValue([
    admin,
    citizen,
    officer,
    otherOfficer,
    inactiveOfficer,
  ])

  vi.spyOn(
    adminComplaintService,
    'assignOfficer',
  ).mockResolvedValue({
    ...complaint,
    officer_id: 3,
    status: 'assigned',
  })

  vi.spyOn(
    adminComplaintService,
    'updatePriority',
  ).mockResolvedValue({
    ...complaint,
    priority: 'critical',
  })

  vi.spyOn(
    adminComplaintService,
    'updateStatus',
  ).mockResolvedValue({
    ...complaint,
    status: 'rejected',
  })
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

describe('Administrator complaint authorization', () => {
  it('redirects anonymous visitors to login', async () => {
    tokenStorage.clear()

    renderApp('/admin/complaints')

    expect(
      await screen.findByRole('heading', {
        name: 'Sign In',
      }),
    ).toBeInTheDocument()

    expect(
      adminComplaintService.list,
    ).not.toHaveBeenCalled()
  })

  it('denies citizen access to complaint administration', async () => {
    fetchMock.mockResolvedValueOnce(
      jsonResponse(citizen),
    )

    renderApp('/admin/complaints/1')

    expect(
      await screen.findByRole('heading', {
        name: 'Welcome, Test Citizen',
      }),
    ).toBeInTheDocument()

    expect(
      adminComplaintService.getById,
    ).not.toHaveBeenCalled()
  })
})

describe('Administrator complaint listing', () => {
  it('displays registered complaints', async () => {
    renderApp('/admin/complaints')

    expect(
      await screen.findByText(complaint.title),
    ).toBeInTheDocument()

    expect(
      screen.getByText(complaint.reference_id),
    ).toBeInTheDocument()
  })

  it('displays an empty complaint list', async () => {
    vi.mocked(
      adminComplaintService.list,
    ).mockResolvedValueOnce({
      items: [],
      total: 0,
    })

    renderApp('/admin/complaints')

    expect(
      await screen.findByText(
        'No complaints found',
      ),
    ).toBeInTheDocument()
  })

  it('handles complaint listing errors', async () => {
    vi.mocked(
      adminComplaintService.list,
    ).mockRejectedValueOnce(
      new Error('Complaints unavailable.'),
    )

    renderApp('/admin/complaints')

    expect(
      await screen.findByRole('alert'),
    ).toHaveTextContent(
      'Complaints unavailable.',
    )
  })

  it('filters complaints by priority', async () => {
    renderApp('/admin/complaints')

    await screen.findByText(complaint.title)

    fireEvent.change(
      screen.getByLabelText('Filter by priority'),
      { target: { value: 'critical' } },
    )

    await waitFor(() => {
      expect(
        adminComplaintService.list,
      ).toHaveBeenLastCalledWith(
        expect.objectContaining({
          priority: 'critical',
          skip: 0,
        }),
        expect.anything(),
      )
    })
  })

  it('searches administrator complaints', async () => {
    renderApp('/admin/complaints')

    await screen.findByText(complaint.title)

    fireEvent.change(
      screen.getByLabelText('Search complaints'),
      { target: { value: 'road' } },
    )

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Search',
      }),
    )

    await waitFor(() => {
      expect(
        adminComplaintService.list,
      ).toHaveBeenLastCalledWith(
        expect.objectContaining({
          search: 'road',
        }),
        expect.anything(),
      )
    })
  })

  it('loads the next page of complaints', async () => {
    vi.mocked(
      adminComplaintService.list,
    ).mockResolvedValue({
      items: [complaint],
      total: 25,
    })

    renderApp('/admin/complaints')

    await screen.findByText(complaint.title)

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Next',
      }),
    )

    await waitFor(() => {
      expect(
        adminComplaintService.list,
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

describe('Administrator complaint management', () => {
  it('displays complaint information and history', async () => {
    renderApp('/admin/complaints/1')

    expect(
      await screen.findByText(
        complaint.description,
      ),
    ).toBeInTheDocument()

    expect(
      screen.getByText(
        'Complaint registered',
      ),
    ).toBeInTheDocument()
  })

  it('shows only eligible department officers', async () => {
    renderApp('/admin/complaints/1')

    expect(
      await screen.findByRole('option', {
        name: 'Road Officer',
      }),
    ).toBeInTheDocument()

    expect(
      screen.queryByRole('option', {
        name: 'Water Officer',
      }),
    ).not.toBeInTheDocument()

    expect(
      screen.queryByRole('option', {
        name: 'Inactive Officer',
      }),
    ).not.toBeInTheDocument()

    expect(
      screen.queryByRole('option', {
        name: 'Test Citizen',
      }),
    ).not.toBeInTheDocument()
  })

  it('assigns an eligible officer', async () => {
    renderApp('/admin/complaints/1')

    await screen.findByRole('option', {
      name: 'Road Officer',
    })

    fireEvent.change(
      screen.getByLabelText('Select officer'),
      { target: { value: '3' } },
    )

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Assign Officer',
      }),
    )

    expect(
      await screen.findByText(
        'Officer assigned successfully.',
      ),
    ).toBeInTheDocument()

    expect(
      adminComplaintService.assignOfficer,
    ).toHaveBeenCalledWith(1, 3)
  })

  it('updates complaint priority', async () => {
    renderApp('/admin/complaints/1')

    fireEvent.change(
      await screen.findByLabelText(
        'Complaint priority',
      ),
      { target: { value: 'critical' } },
    )

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Update Priority',
      }),
    )

    expect(
      await screen.findByText(
        'Complaint priority updated successfully.',
      ),
    ).toBeInTheDocument()

    expect(
      adminComplaintService.updatePriority,
    ).toHaveBeenCalledWith(
      1,
      'critical',
    )
  })

  it('updates an allowed complaint status', async () => {
    renderApp('/admin/complaints/1')

    fireEvent.change(
      await screen.findByLabelText(
        'New complaint status',
      ),
      { target: { value: 'rejected' } },
    )

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Update Status',
      }),
    )

    expect(
      await screen.findByText(
        'Complaint status updated successfully.',
      ),
    ).toBeInTheDocument()

    expect(
      adminComplaintService.updateStatus,
    ).toHaveBeenCalledWith(
      1,
      'rejected',
    )

    expect(
      screen.queryByRole('button', {
        name: 'Update Status',
      }),
    ).not.toBeInTheDocument()
  })

  it('displays assignment errors', async () => {
    vi.mocked(
      adminComplaintService.assignOfficer,
    ).mockRejectedValueOnce(
      new Error('Officer assignment failed.'),
    )

    renderApp('/admin/complaints/1')

    await screen.findByRole('option', {
      name: 'Road Officer',
    })

    fireEvent.change(
      screen.getByLabelText('Select officer'),
      { target: { value: '3' } },
    )

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Assign Officer',
      }),
    )

    expect(
      await screen.findByRole('alert'),
    ).toHaveTextContent(
      'Officer assignment failed.',
    )
  })

  it('prevents mutations of closed complaints', async () => {
    vi.mocked(
      adminComplaintService.getById,
    ).mockResolvedValueOnce({
      ...complaint,
      status: 'closed',
    })

    renderApp('/admin/complaints/1')

    await screen.findByText(
      complaint.description,
    )

    expect(
      screen.queryByRole('button', {
        name: 'Assign Officer',
      }),
    ).not.toBeInTheDocument()

    expect(
      screen.queryByRole('button', {
        name: 'Update Priority',
      }),
    ).not.toBeInTheDocument()

    expect(
      screen.queryByRole('button', {
        name: 'Update Status',
      }),
    ).not.toBeInTheDocument()
  })
})
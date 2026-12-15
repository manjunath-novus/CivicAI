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
  complaintService,
} from '../services/complaintService'

import type {
  Complaint,
} from '../types/complaint'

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

const complaint: Complaint = {
  id: 1,
  reference_id: 'CIV-2026-ABCDEF123456',
  title: 'Damaged road near junction',
  category: 'pothole',
  priority: 'medium',
  status: 'pending',
  citizen_id: 1,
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

const history = [
  {
    id: 1,
    old_status: null,
    new_status: 'pending',
    changed_by: 1,
    remarks: 'Complaint registered',
    created_at: '2026-01-01T00:00:00Z',
  },
]

const fetchMock = vi.fn<typeof fetch>()

function jsonResponse(data: unknown, status = 200) {
  return new Response(JSON.stringify(data), {
    status,
    headers: {
      'Content-Type': 'application/json',
    },
  })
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

function fillComplaintForm() {
  fireEvent.change(
    screen.getByLabelText('Complaint category'),
    { target: { value: 'pothole' } },
  )

  fireEvent.change(
    screen.getByLabelText('Complaint title'),
    { target: { value: complaint.title } },
  )

  fireEvent.change(
    screen.getByLabelText('Description'),
    { target: { value: complaint.description } },
  )

  fireEvent.change(
    screen.getByLabelText('Location address'),
    { target: { value: complaint.address } },
  )
}

beforeEach(() => {
  sessionStorage.clear()

  tokenStorage.set('citizen-token')

  fetchMock.mockReset()

  fetchMock.mockImplementation(async (input) => {
    const url = new URL(String(input))

    if (url.pathname.endsWith('/auth/me')) {
      return jsonResponse(citizen)
    }

    if (url.pathname.endsWith('/history')) {
      return jsonResponse(history)
    }

    if (url.pathname.endsWith('/complaints/1')) {
      return jsonResponse(complaint)
    }

    if (url.pathname.includes('/reference/')) {
      return jsonResponse(complaint)
    }

    if (url.pathname.endsWith('/complaints')) {
      return jsonResponse({
        items: [complaint],
        total: 1,
      })
    }

    throw new Error(`Unexpected request: ${url}`)
  })

  vi.stubGlobal('fetch', fetchMock)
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

describe('Citizen complaint management', () => {
  it('renders the citizen complaint list', async () => {
    renderApp('/complaints')

    expect(
      await screen.findByRole('heading', {
        name: complaint.title,
      }),
    ).toBeInTheDocument()

    expect(
      screen.getByText(complaint.reference_id),
    ).toBeInTheDocument()
  })

  it('renders an empty complaint list', async () => {
    vi.spyOn(
      complaintService,
      'list',
    ).mockResolvedValue({
      items: [],
      total: 0,
    })

    renderApp('/complaints')

    expect(
      await screen.findByText('No complaints found'),
    ).toBeInTheDocument()
  })

  it('handles complaint listing errors', async () => {
    vi.spyOn(
      complaintService,
      'list',
    ).mockRejectedValue(
      new Error('Unable to load complaints.'),
    )

    renderApp('/complaints')

    expect(
      await screen.findByRole('alert'),
    ).toHaveTextContent('Unable to load complaints.')
  })

  it('filters complaints by category', async () => {
    const spy = vi.spyOn(complaintService, 'list')

    renderApp('/complaints')

    await screen.findByText(complaint.reference_id)

    fireEvent.change(
      screen.getByLabelText('Filter by category'),
      { target: { value: 'pothole' } },
    )

    await waitFor(() => {
      expect(spy).toHaveBeenLastCalledWith(
        expect.objectContaining({
          category: 'pothole',
          skip: 0,
        }),
        expect.anything(),
      )
    })
  })

  it('filters complaints by status', async () => {
    const spy = vi.spyOn(complaintService, 'list')

    renderApp('/complaints')

    await screen.findByText(complaint.reference_id)

    fireEvent.change(
      screen.getByLabelText('Filter by status'),
      { target: { value: 'pending' } },
    )

    await waitFor(() => {
      expect(spy).toHaveBeenLastCalledWith(
        expect.objectContaining({
          status: 'pending',
        }),
        expect.anything(),
      )
    })
  })

  it('searches citizen complaints', async () => {
    const spy = vi.spyOn(complaintService, 'list')

    renderApp('/complaints')

    await screen.findByText(complaint.reference_id)

    fireEvent.change(
      screen.getByLabelText('Search complaints'),
      { target: { value: 'road' } },
    )

    fireEvent.click(
      screen.getByRole('button', { name: 'Search' }),
    )

    await waitFor(() => {
      expect(spy).toHaveBeenLastCalledWith(
        expect.objectContaining({
          search: 'road',
        }),
        expect.anything(),
      )
    })
  })

  it('clears complaint filters', async () => {
    renderApp('/complaints')

    await screen.findByText(complaint.reference_id)

    fireEvent.change(
      screen.getByLabelText('Filter by status'),
      { target: { value: 'pending' } },
    )

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Clear Filters',
      }),
    )

    expect(
      screen.getByLabelText('Filter by status'),
    ).toHaveValue('')
  })

  it('loads the next page of complaints', async () => {
    const spy = vi.spyOn(
      complaintService,
      'list',
    ).mockResolvedValue({
      items: [complaint],
      total: 20,
    })

    renderApp('/complaints')

    await screen.findByText(complaint.reference_id)

    fireEvent.click(
      screen.getByRole('button', { name: 'Next' }),
    )

    await waitFor(() => {
      expect(spy).toHaveBeenLastCalledWith(
        expect.objectContaining({
          skip: 9,
          limit: 9,
        }),
        expect.anything(),
      )
    })
  })

  it('tracks complaints using reference numbers', async () => {
    renderApp('/complaints')

    const input = await screen.findByLabelText(
      'Complaint reference number',
    )

    fireEvent.change(input, {
      target: { value: complaint.reference_id },
    })

    fireEvent.click(
      screen.getByRole('button', { name: 'Track' }),
    )

    expect(
      await screen.findByRole('heading', {
        name: 'Complaint Details',
      }),
    ).toBeInTheDocument()
  })

  it('displays tracking errors', async () => {
    vi.spyOn(
      complaintService,
      'getByReference',
    ).mockRejectedValue(
      new Error('Complaint not found.'),
    )

    renderApp('/complaints')

    fireEvent.change(
      await screen.findByLabelText(
        'Complaint reference number',
      ),
      { target: { value: 'CIV-2026-000000000000' } },
    )

    fireEvent.click(
      screen.getByRole('button', { name: 'Track' }),
    )

    expect(
      await screen.findByRole('alert'),
    ).toHaveTextContent('Complaint not found.')
  })

  it('renders the complaint registration form', async () => {
    renderApp('/complaints/new')

    expect(
      await screen.findByLabelText('Complaint category'),
    ).toBeInTheDocument()

    expect(
      screen.getByLabelText('Description'),
    ).toBeInTheDocument()
  })

  it('registers a complaint successfully', async () => {
    const spy = vi.spyOn(
      complaintService,
      'create',
    ).mockResolvedValue(complaint)

    renderApp('/complaints/new')

    await screen.findByLabelText('Complaint category')

    fillComplaintForm()

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Submit Complaint',
      }),
    )

    expect(
      await screen.findByText(
        'Complaint registered successfully.',
      ),
    ).toBeInTheDocument()

    expect(spy).toHaveBeenCalledWith({
      title: complaint.title,
      category: complaint.category,
      description: complaint.description,
      address: complaint.address,
    })
  })

  it('handles complaint registration failure', async () => {
    vi.spyOn(
      complaintService,
      'create',
    ).mockRejectedValue(
      new Error('Complaint registration failed.'),
    )

    renderApp('/complaints/new')

    await screen.findByLabelText('Complaint category')

    fillComplaintForm()

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Submit Complaint',
      }),
    )

    expect(
      await screen.findByRole('alert'),
    ).toHaveTextContent(
      'Complaint registration failed.',
    )
  })

  it('displays complaint details and address', async () => {
    renderApp('/complaints/1')

    expect(
      await screen.findByText(complaint.description),
    ).toBeInTheDocument()

    expect(
      screen.getByText(complaint.address),
    ).toBeInTheDocument()
  })

  it('displays complaint status history', async () => {
    renderApp('/complaints/1')

    expect(
      await screen.findByText('Complaint registered'),
    ).toBeInTheDocument()
  })

  it('does not permit closing a pending complaint', async () => {
    renderApp('/complaints/1')

    await screen.findByText(complaint.description)

    expect(
      screen.queryByRole('button', {
        name: 'Close Complaint',
      }),
    ).not.toBeInTheDocument()
  })

  it('closes a resolved complaint', async () => {
    vi.spyOn(
      complaintService,
      'getById',
    ).mockResolvedValue({
      ...complaint,
      status: 'resolved',
    })

    const spy = vi.spyOn(
      complaintService,
      'updateStatus',
    ).mockResolvedValue({
      ...complaint,
      status: 'closed',
    })

    renderApp('/complaints/1')

    fireEvent.click(
      await screen.findByRole('button', {
        name: 'Close Complaint',
      }),
    )

    expect(
      await screen.findByText('Closed'),
    ).toBeInTheDocument()

    expect(spy).toHaveBeenCalledWith(1, 'closed')
  })

  it('reopens a resolved complaint', async () => {
    vi.spyOn(
      complaintService,
      'getById',
    ).mockResolvedValue({
      ...complaint,
      status: 'resolved',
    })

    const spy = vi.spyOn(
      complaintService,
      'updateStatus',
    ).mockResolvedValue({
      ...complaint,
      status: 'in_progress',
    })

    renderApp('/complaints/1')

    fireEvent.click(
      await screen.findByRole('button', {
        name: 'Reopen Complaint',
      }),
    )

    expect(
      await screen.findByText('In Progress'),
    ).toBeInTheDocument()

    expect(spy).toHaveBeenCalledWith(
      1,
      'in_progress',
    )
  })

  it('handles invalid complaint identifiers', async () => {
    renderApp('/complaints/invalid')

    expect(
      await screen.findByRole('heading', {
        name: 'Invalid complaint ID',
      }),
    ).toBeInTheDocument()
  })

  it('loads citizen dashboard statistics', async () => {
    renderApp('/dashboard')

    expect(
      await screen.findByText('Total Complaints'),
    ).toBeInTheDocument()

    expect(
      screen.getByText('Recent Complaints'),
    ).toBeInTheDocument()
  })
})
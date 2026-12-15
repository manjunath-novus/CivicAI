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
  within,
} from '@testing-library/react'

import '@testing-library/jest-dom/vitest'

import { MemoryRouter } from 'react-router-dom'

import App from '../App'
import AuthProvider from '../context/AuthProvider'

import {
  tokenStorage,
} from '../services/api'

import {
  adminService,
} from '../services/adminService'

import type {
  User,
} from '../types/auth'

import type {
  Department,
} from '../types/admin'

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
  name: 'Test Officer',
  email: 'officer@example.com',
  role: 'officer',
  department_id: 1,
}

const departments: Department[] = [
  {
    id: 1,
    name: 'Road Maintenance',
    description: 'Municipal road services',
    is_active: true,
  },
  {
    id: 2,
    name: 'Inactive Department',
    description: 'Inactive services',
    is_active: false,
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

function fillOfficerForm() {
  const fields = [
    ['Full name', 'New Officer'],
    ['Email address', 'new.officer@example.com'],
    ['Mobile number', '9876543210'],
    ['Initial password', 'TestOfficer#2026'],
    ['Department', '1'],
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
    adminService,
    'getDashboard',
  ).mockResolvedValue({
    total_users: 3,
    total_departments: 2,
    total_officers: 1,
    total_complaints: 5,
  })

  vi.spyOn(
    adminService,
    'getUsers',
  ).mockResolvedValue([
    admin,
    citizen,
    officer,
  ])

  vi.spyOn(
    adminService,
    'getDepartments',
  ).mockResolvedValue(departments)

  vi.spyOn(
    adminService,
    'createDepartment',
  ).mockResolvedValue({
    id: 3,
    name: 'Traffic Management',
    description: 'Municipal traffic services',
    is_active: true,
  })

  vi.spyOn(
    adminService,
    'createOfficer',
  ).mockResolvedValue({
    ...officer,
    id: 4,
    name: 'New Officer',
    email: 'new.officer@example.com',
  })
})

afterEach(() => {
  cleanup()
  vi.restoreAllMocks()
  vi.unstubAllGlobals()
  sessionStorage.clear()
})

describe('Administrator portal authorization', () => {
  it('redirects anonymous users to login', async () => {
    tokenStorage.clear()

    renderApp('/admin')

    expect(
      await screen.findByRole('heading', {
        name: 'Sign In',
      }),
    ).toBeInTheDocument()

    expect(
      adminService.getDashboard,
    ).not.toHaveBeenCalled()
  })

  it('denies citizen access to admin routes', async () => {
    fetchMock.mockResolvedValueOnce(
      jsonResponse(citizen),
    )

    renderApp('/admin/users')

    expect(
      await screen.findByRole('heading', {
        name: 'Welcome, Test Citizen',
      }),
    ).toBeInTheDocument()

    expect(
      adminService.getUsers,
    ).not.toHaveBeenCalled()
  })

  it('denies officer access to admin routes', async () => {
    fetchMock.mockResolvedValueOnce(
      jsonResponse(officer),
    )

    renderApp('/admin/departments')

    expect(
      await screen.findByRole('heading', {
        name: 'Municipal Officer Workspace',
      }),
    ).toBeInTheDocument()

    expect(
      adminService.getDepartments,
    ).not.toHaveBeenCalled()
  })

  it('allows administrators into the portal', async () => {
    renderApp('/admin')

    expect(
      await screen.findByRole('heading', {
        name: 'Administrator Dashboard',
      }),
    ).toBeInTheDocument()
  })
})

describe('Administrator dashboard', () => {
  it('displays backend dashboard statistics', async () => {
    renderApp('/admin')

    const metric =
      await screen.findByText('Total Users')

    expect(metric.parentElement).toHaveTextContent('3')

    expect(
      screen.getByText('Total Complaints'),
    ).toBeInTheDocument()
  })

  it('handles dashboard loading errors', async () => {
    vi.mocked(
      adminService.getDashboard,
    ).mockRejectedValueOnce(
      new Error('Dashboard unavailable.'),
    )

    renderApp('/admin')

    expect(
      await screen.findByRole('alert'),
    ).toHaveTextContent('Dashboard unavailable.')
  })
})

describe('Administrator user management', () => {
  it('displays registered users', async () => {
    renderApp('/admin/users')

    expect(
      await screen.findByText(citizen.email),
    ).toBeInTheDocument()

    expect(
      screen.getByText(officer.email),
    ).toBeInTheDocument()
  })

  it('filters users by role', async () => {
    renderApp('/admin/users')

    await screen.findByText(citizen.email)

    fireEvent.change(
      screen.getByLabelText('Filter users by role'),
      { target: { value: 'officer' } },
    )

    expect(
      screen.getByText(officer.email),
    ).toBeInTheDocument()

    expect(
      screen.queryByText(citizen.email),
    ).not.toBeInTheDocument()
  })

  it('searches users by email', async () => {
    renderApp('/admin/users')

    await screen.findByText(citizen.email)

    fireEvent.change(
      screen.getByLabelText('Search users'),
      { target: { value: 'citizen@example.com' } },
    )

    expect(
      screen.getByText(citizen.email),
    ).toBeInTheDocument()

    expect(
      screen.queryByText(officer.email),
    ).not.toBeInTheDocument()
  })
})

describe('Department management', () => {
  it('displays municipal departments', async () => {
    renderApp('/admin/departments')

    expect(
      await screen.findByRole('heading', {
        name: 'Road Maintenance',
      }),
    ).toBeInTheDocument()
  })

  it('creates a municipal department', async () => {
    renderApp('/admin/departments')

    await screen.findByText('Road Maintenance')

    fireEvent.change(
      screen.getByLabelText('Department name'),
      { target: { value: 'Traffic Management' } },
    )

    fireEvent.change(
      screen.getByLabelText(
        'Department description',
      ),
      {
        target: {
          value: 'Municipal traffic services',
        },
      },
    )

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Create Department',
      }),
    )

    expect(
      await screen.findByText(
        'Traffic Management created successfully.',
      ),
    ).toBeInTheDocument()

    expect(
      adminService.createDepartment,
    ).toHaveBeenCalledWith({
      name: 'Traffic Management',
      description: 'Municipal traffic services',
    })
  })

  it('displays department creation errors', async () => {
    vi.mocked(
      adminService.createDepartment,
    ).mockRejectedValueOnce(
      new Error('Department already exists.'),
    )

    renderApp('/admin/departments')

    await screen.findByText('Road Maintenance')

    fireEvent.change(
      screen.getByLabelText('Department name'),
      { target: { value: 'Road Maintenance' } },
    )

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Create Department',
      }),
    )

    expect(
      await screen.findByRole('alert'),
    ).toHaveTextContent(
      'Department already exists.',
    )
  })
})

describe('Municipal officer creation', () => {
  it('allows only active departments to be selected', async () => {
    renderApp('/admin/officers/new')

    await screen.findByRole('option', {
      name: 'Road Maintenance',
    })

    const select =
      screen.getByLabelText('Department')

    expect(
      within(select).getByRole('option', {
        name: 'Road Maintenance',
      }),
    ).toBeInTheDocument()

    expect(
      within(select).queryByRole('option', {
        name: 'Inactive Department',
      }),
    ).not.toBeInTheDocument()
  })

  it('creates a municipal officer', async () => {
    renderApp('/admin/officers/new')

    await screen.findByRole('option', {
      name: 'Road Maintenance',
    })

    fillOfficerForm()

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Create Officer',
      }),
    )

    expect(
      await screen.findByText(
        'Officer New Officer created successfully.',
      ),
    ).toBeInTheDocument()

    expect(
      adminService.createOfficer,
    ).toHaveBeenCalledWith({
      name: 'New Officer',
      email: 'new.officer@example.com',
      phone: '9876543210',
      password: 'TestOfficer#2026',
      department_id: 1,
    })

    expect(
      screen.getByLabelText('Initial password'),
    ).toHaveValue('')
  })

  it('displays officer creation errors', async () => {
    vi.mocked(
      adminService.createOfficer,
    ).mockRejectedValueOnce(
      new Error('Email already registered.'),
    )

    renderApp('/admin/officers/new')

    await screen.findByRole('option', {
      name: 'Road Maintenance',
    })

    fillOfficerForm()

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Create Officer',
      }),
    )

    expect(
      await screen.findByRole('alert'),
    ).toHaveTextContent(
      'Email already registered.',
    )
  })
})
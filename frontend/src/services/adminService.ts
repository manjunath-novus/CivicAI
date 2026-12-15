import { apiRequest } from './api'

import type { User } from '../types/auth'

import type {
  Department,
  DepartmentCreate,
  OfficerCreate,
  AdminDashboardData,
} from '../types/admin'

type ListResponse<T> =
  | T[]
  | {
      items: T[]
      total: number
    }

function extractItems<T>(
  response: ListResponse<T>,
): T[] {
  if (Array.isArray(response)) {
    return response
  }

  if (Array.isArray(response?.items)) {
    return response.items
  }

  throw new Error('Unexpected API list response.')
}

export const adminService = {
  getDashboard(
    signal?: AbortSignal,
  ): Promise<AdminDashboardData> {
    return apiRequest<AdminDashboardData>(
      '/admin/dashboard',
      { signal },
    )
  },

  async getUsers(
    signal?: AbortSignal,
  ): Promise<User[]> {
    const response =
      await apiRequest<ListResponse<User>>(
        '/admin/users',
        { signal },
      )

    return extractItems(response)
  },

  async getDepartments(
    signal?: AbortSignal,
  ): Promise<Department[]> {
    const response =
      await apiRequest<ListResponse<Department>>(
        '/departments',
        { signal },
      )

    return extractItems(response)
  },

  createDepartment(
    data: DepartmentCreate,
  ): Promise<Department> {
    return apiRequest<Department>(
      '/admin/departments',
      {
        method: 'POST',
        body: JSON.stringify(data),
      },
    )
  },

  createOfficer(
    data: OfficerCreate,
  ): Promise<User> {
    return apiRequest<User>(
      '/admin/officers',
      {
        method: 'POST',
        body: JSON.stringify(data),
      },
    )
  },
}
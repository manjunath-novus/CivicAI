import type { RegisterData } from './auth'

export interface Department {
  id: number
  name: string
  description: string | null
  is_active: boolean
}

export interface DepartmentCreate {
  name: string
  description: string
}

export interface OfficerCreate extends RegisterData {
  department_id: number
}

export interface AdminDashboardData {
  [key: string]: unknown
}
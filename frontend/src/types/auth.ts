export type UserRole = 'citizen' | 'admin' | 'officer'

export interface User {
  id: number
  name: string
  email: string
  phone: string
  role: UserRole
  is_active: boolean
  department_id: number | null
  created_at: string
}

export interface LoginCredentials {
  email: string
  password: string
}

export interface RegisterData {
  name: string
  email: string
  phone: string
  password: string
}

export interface TokenResponse {
  access_token: string
  token_type: string
}
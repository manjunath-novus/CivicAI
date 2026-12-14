import { createContext } from 'react'

import type {
  User,
  LoginCredentials,
  RegisterData,
} from '../types/auth'

export interface AuthContextValue {
  user: User | null
  loading: boolean
  isAuthenticated: boolean
  login: (credentials: LoginCredentials) => Promise<User>
  register: (data: RegisterData) => Promise<User>
  logout: () => void
}

export const AuthContext =
  createContext<AuthContextValue | undefined>(undefined)
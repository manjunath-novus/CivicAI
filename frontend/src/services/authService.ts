import { apiRequest } from './api'

import type {
  User,
  LoginCredentials,
  RegisterData,
  TokenResponse,
} from '../types/auth'

export const authService = {
  login(
    credentials: LoginCredentials,
  ): Promise<TokenResponse> {
    const body = new URLSearchParams()

    body.set('username', credentials.email)
    body.set('password', credentials.password)

    return apiRequest<TokenResponse>('/auth/login', {
      method: 'POST',
      authenticated: false,
      headers: {
        'Content-Type':
          'application/x-www-form-urlencoded',
      },
      body: body.toString(),
    })
  },

  register(data: RegisterData): Promise<User> {
    return apiRequest<User>('/auth/register', {
      method: 'POST',
      authenticated: false,
      body: JSON.stringify(data),
    })
  },

  getCurrentUser(): Promise<User> {
    return apiRequest<User>('/auth/me')
  },
}
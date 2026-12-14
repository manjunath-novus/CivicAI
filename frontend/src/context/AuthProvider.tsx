import {
  useCallback,
  useEffect,
  useState,
} from 'react'

import type { ReactNode } from 'react'

import { AuthContext } from './authContext'
import { authService } from '../services/authService'

import {
  AUTH_EXPIRED_EVENT,
  tokenStorage,
} from '../services/api'

import type {
  User,
  LoginCredentials,
  RegisterData,
} from '../types/auth'

interface AuthProviderProps {
  children: ReactNode
}

export default function AuthProvider({
  children,
}: AuthProviderProps) {
  const [user, setUser] = useState<User | null>(null)

  const [loading, setLoading] = useState(
    () => Boolean(tokenStorage.get()),
  )

  const logout = useCallback(() => {
    tokenStorage.clear()
    setUser(null)
    setLoading(false)
  }, [])

  useEffect(() => {
    window.addEventListener(
      AUTH_EXPIRED_EVENT,
      logout,
    )

    return () => {
      window.removeEventListener(
        AUTH_EXPIRED_EVENT,
        logout,
      )
    }
  }, [logout])

  useEffect(() => {
    const token = tokenStorage.get()

    if (!token) {
      return
    }

    let cancelled = false

    authService
      .getCurrentUser()
      .then((currentUser) => {
        if (
          !cancelled &&
          tokenStorage.get() === token
        ) {
          setUser(currentUser)
        }
      })
      .catch(() => {
        if (
          !cancelled &&
          tokenStorage.get() === token
        ) {
          logout()
        }
      })
      .finally(() => {
        if (!cancelled) {
          setLoading(false)
        }
      })

    return () => {
      cancelled = true
    }
  }, [logout])

  async function login(
    credentials: LoginCredentials,
  ): Promise<User> {
    const tokens = await authService.login(credentials)

    tokenStorage.set(tokens.access_token)

    try {
      const currentUser =
        await authService.getCurrentUser()

      setUser(currentUser)

      return currentUser
    } catch (error) {
      logout()
      throw error
    }
  }

  async function register(
    data: RegisterData,
  ): Promise<User> {
    return authService.register(data)
  }

  return (
    <AuthContext.Provider
      value={{
        user,
        loading,
        isAuthenticated: Boolean(user),
        login,
        register,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  )
}
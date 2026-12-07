import { useQueryClient } from '@tanstack/react-query'
import { type ReactNode, useCallback, useEffect, useMemo, useState } from 'react'
import { ApiError, apiFetch } from '../api/client'
import type { TokenResponse, User } from '../api/types'
import { AuthContext, type AuthState } from './AuthContext'
import { LOGOUT_EVENT, clearToken, getToken, setToken } from './token'

export function AuthProvider({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient()
  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(() => getToken() !== null)

  // Validate a token left over from a previous visit.
  useEffect(() => {
    if (!getToken()) return
    apiFetch<User>('/auth/me')
      .then(setUser)
      .catch((err) => {
        // Only a rejected token is dropped. A server that is down or still starting (502/500,
        // network error) says nothing about the token: keep it so a reload restores the session.
        if (err instanceof ApiError && err.status === 401) clearToken()
      })
      .finally(() => setLoading(false))
  }, [])

  const logout = useCallback(() => {
    clearToken()
    setUser(null)
    queryClient.clear()
  }, [queryClient])

  useEffect(() => {
    window.addEventListener(LOGOUT_EVENT, logout)
    return () => window.removeEventListener(LOGOUT_EVENT, logout)
  }, [logout])

  const login = useCallback(async (email: string, password: string) => {
    const res = await apiFetch<TokenResponse>('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    })
    setToken(res.access_token)
    setUser(res.user)
    return res.user
  }, [])

  const value = useMemo<AuthState>(
    () => ({ user, loading, login, logout }),
    [user, loading, login, logout],
  )
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

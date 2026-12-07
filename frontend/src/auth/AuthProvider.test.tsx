import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { jsonResponse, makeUser, mockApi } from '../test/utils'
import { useAuth } from './AuthContext'
import { AuthProvider } from './AuthProvider'
import { getToken, setToken } from './token'

function Probe() {
  const { user, loading } = useAuth()
  return <p>{loading ? 'loading' : (user?.full_name ?? 'anonymous')}</p>
}

function renderProvider() {
  render(
    <QueryClientProvider client={new QueryClient()}>
      <AuthProvider>
        <Probe />
      </AuthProvider>
    </QueryClientProvider>,
  )
}

describe('AuthProvider session restore', () => {
  afterEach(() => {
    vi.unstubAllGlobals()
    localStorage.clear()
  })

  it('restores the user from a stored token', async () => {
    setToken('stored')
    mockApi({ 'GET /api/auth/me': makeUser({ full_name: 'Ali Çelik' }) })
    renderProvider()
    expect(await screen.findByText('Ali Çelik')).toBeInTheDocument()
  })

  it('drops the token when the server says it is invalid (401)', async () => {
    setToken('expired')
    mockApi({
      'GET /api/auth/me': jsonResponse({ detail: { code: 'invalid_token', message: 'x' } }, 401),
    })
    renderProvider()
    expect(await screen.findByText('anonymous')).toBeInTheDocument()
    expect(getToken()).toBeNull()
  })

  it.each([502, 500])(
    'keeps the token when the server is unavailable (%i), so a reload can restore the session',
    async (status) => {
      setToken('still-valid')
      mockApi({ 'GET /api/auth/me': jsonResponse({ detail: 'Bad Gateway' }, status) })
      renderProvider()
      expect(await screen.findByText('anonymous')).toBeInTheDocument()
      expect(getToken()).toBe('still-valid')
    },
  )
})

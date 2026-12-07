import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render } from '@testing-library/react'
import type { ReactElement } from 'react'
import { MemoryRouter } from 'react-router-dom'
import { vi } from 'vitest'
import type { User } from '../api/types'
import { AuthContext, type AuthState } from '../auth/AuthContext'

export function makeUser(overrides: Partial<User> = {}): User {
  return {
    id: 1,
    email: 'ali@example.com',
    full_name: 'Ali Çelik',
    role: 'EMPLOYEE',
    manager_id: null,
    hire_date: '2023-06-15',
    is_active: true,
    ...overrides,
  }
}

/** Render with a fixed auth state, a router at `path`, and a fresh query client. */
export function renderWithAuth(
  ui: ReactElement,
  { auth = {}, path = '/' }: { auth?: Partial<AuthState>; path?: string } = {},
) {
  const value: AuthState = {
    user: null,
    loading: false,
    login: vi.fn(),
    logout: vi.fn(),
    ...auth,
  }
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  return render(
    <QueryClientProvider client={client}>
      <AuthContext.Provider value={value}>
        <MemoryRouter initialEntries={[path]}>{ui}</MemoryRouter>
      </AuthContext.Provider>
    </QueryClientProvider>,
  )
}

export function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  })
}

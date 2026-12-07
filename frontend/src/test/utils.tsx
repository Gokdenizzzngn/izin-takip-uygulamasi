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

type Handler = unknown | ((init: RequestInit, url: URL) => unknown)

/**
 * Stub fetch with handlers keyed by "METHOD /path" (query string ignored, e.g.
 * "GET /api/leave-requests"). Unmatched calls fail loudly with 404 so a test never passes on
 * accidental data. Returns the mock to inspect calls.
 */
export function mockApi(handlers: Record<string, Handler>) {
  const fn = vi.fn(async (input: RequestInfo | URL, init: RequestInit = {}) => {
    const url = new URL(String(input), 'http://localhost')
    const key = `${(init.method ?? 'GET').toUpperCase()} ${url.pathname}`
    if (!(key in handlers)) {
      return jsonResponse({ detail: { code: 'not_mocked', message: `unmocked ${key}` } }, 404)
    }
    const h = handlers[key]
    const result = typeof h === 'function' ? await h(init, url) : h
    return result instanceof Response ? result : jsonResponse(result)
  })
  vi.stubGlobal('fetch', fn)
  return fn
}

/** Calls made to `METHOD /path`, with parsed JSON bodies. */
export function callsTo(fn: ReturnType<typeof mockApi>, key: string) {
  return fn.mock.calls
    .filter(([input, init]) => {
      const url = new URL(String(input), 'http://localhost')
      return (
        `${((init as RequestInit | undefined)?.method ?? 'GET').toUpperCase()} ${url.pathname}` ===
        key
      )
    })
    .map(([input, init]) => ({
      url: new URL(String(input), 'http://localhost'),
      body: (init as RequestInit | undefined)?.body
        ? JSON.parse(String((init as RequestInit).body))
        : undefined,
    }))
}

export const emptyBalance = {
  earned: 90,
  adjustment: 0,
  used: 0,
  pending: 0,
  remaining: 90,
  available: 90,
  service_years: 6,
}

/** Handlers so any page can render with empty data. */
export const baseHandlers: Record<string, unknown> = {
  'GET /api/health': { status: 'ok', database: 'ok' },
  'GET /api/me/balance': emptyBalance,
  'GET /api/leave-requests': [],
  'GET /api/advance-requests': [],
  'GET /api/team': [],
  'GET /api/users': [],
  'GET /api/holidays': [],
  'GET /api/dashboard/summary': {
    actionable_count: 0,
    pending_leave_count: 0,
    pending_advance_count: 0,
    pending_advance_total: '0',
    approved_leave_days_this_month: 0,
    on_leave_today: [],
    on_leave_this_week: [],
  },
}

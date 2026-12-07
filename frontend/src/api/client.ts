import { LOGOUT_EVENT, clearToken, getToken } from '../auth/token'

export class ApiError extends Error {
  readonly status: number
  readonly code?: string

  constructor(status: number, message: string, code?: string) {
    super(message)
    this.status = status
    this.code = code
  }
}

export async function apiFetch<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers)
  if (init.body && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json')
  }
  const token = getToken()
  if (token && !headers.has('Authorization')) {
    headers.set('Authorization', `Bearer ${token}`)
  }

  const response = await fetch(`/api${path}`, { ...init, headers })
  const body = response.status === 204 ? null : await response.json().catch(() => null)

  if (!response.ok) {
    // A rejected token (expired, user deactivated...) ends the session everywhere.
    if (response.status === 401 && token) {
      clearToken()
      window.dispatchEvent(new Event(LOGOUT_EVENT))
    }
    const detail = body?.detail
    const message =
      typeof detail === 'string' ? detail : (detail?.message ?? 'Beklenmeyen bir hata oluştu.')
    throw new ApiError(response.status, message, detail?.code)
  }
  return body as T
}

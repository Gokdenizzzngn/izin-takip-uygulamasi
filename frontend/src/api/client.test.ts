import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { LOGOUT_EVENT, getToken, setToken } from '../auth/token'
import { jsonResponse } from '../test/utils'
import { ApiError, apiFetch } from './client'

describe('apiFetch', () => {
  beforeEach(() => {
    localStorage.clear()
  })
  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it('sends the stored token as a Bearer header', async () => {
    setToken('abc')
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse({ ok: true }))
    vi.stubGlobal('fetch', fetchMock)

    await apiFetch('/auth/me')

    const headers = fetchMock.mock.calls[0][1].headers as Headers
    expect(headers.get('Authorization')).toBe('Bearer abc')
  })

  it('turns the uniform error body into an ApiError with code and message', async () => {
    vi.stubGlobal(
      'fetch',
      vi
        .fn()
        .mockResolvedValue(
          jsonResponse({ detail: { code: 'forbidden', message: 'Yetkiniz yok.' } }, 403),
        ),
    )

    const error = await apiFetch('/x').catch((e: unknown) => e)

    expect(error).toBeInstanceOf(ApiError)
    expect(error).toMatchObject({ status: 403, code: 'forbidden', message: 'Yetkiniz yok.' })
  })

  it('clears the token and fires a logout event when the token is rejected', async () => {
    setToken('expired')
    vi.stubGlobal(
      'fetch',
      vi
        .fn()
        .mockResolvedValue(
          jsonResponse({ detail: { code: 'token_expired', message: 'Süre doldu.' } }, 401),
        ),
    )
    const onLogout = vi.fn()
    window.addEventListener(LOGOUT_EVENT, onLogout)

    await expect(apiFetch('/auth/me')).rejects.toBeInstanceOf(ApiError)

    expect(getToken()).toBeNull()
    expect(onLogout).toHaveBeenCalledOnce()
    window.removeEventListener(LOGOUT_EVENT, onLogout)
  })

  it('does not fire a logout event for a failed login (no token yet)', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(jsonResponse({ detail: { code: 'invalid_credentials' } }, 401)),
    )
    const onLogout = vi.fn()
    window.addEventListener(LOGOUT_EVENT, onLogout)

    await expect(apiFetch('/auth/login', { method: 'POST' })).rejects.toBeInstanceOf(ApiError)

    expect(onLogout).not.toHaveBeenCalled()
    window.removeEventListener(LOGOUT_EVENT, onLogout)
  })
})

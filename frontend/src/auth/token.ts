const KEY = 'izin_takip_token'

// Fired when the API rejects our token, so the auth state can reset from anywhere.
export const LOGOUT_EVENT = 'auth:logout'

export function getToken(): string | null {
  return localStorage.getItem(KEY)
}

export function setToken(token: string): void {
  localStorage.setItem(KEY, token)
}

export function clearToken(): void {
  localStorage.removeItem(KEY)
}

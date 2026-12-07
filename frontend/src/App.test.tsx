import { screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import App from './App'
import { jsonResponse, makeUser, renderWithAuth } from './test/utils'

describe('App routing and role guards', () => {
  beforeEach(() => {
    // Layout renders SystemStatus, which calls /api/health.
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(jsonResponse({ status: 'ok', database: 'ok' })),
    )
  })
  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it('redirects anonymous users to the login page', () => {
    renderWithAuth(<App />, { path: '/talepler' })

    expect(screen.getByRole('button', { name: 'Giriş yap' })).toBeInTheDocument()
  })

  it('shows a loading state while the stored session is validated', () => {
    renderWithAuth(<App />, { auth: { loading: true } })

    expect(screen.getByText('Yükleniyor…')).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Giriş yap' })).not.toBeInTheDocument()
  })

  it.each([
    ['EMPLOYEE', ['Panom', 'Taleplerim'], ['Yönetici Paneli', 'İK İşlemleri']],
    ['MANAGER', ['Panom', 'Taleplerim', 'Yönetici Paneli'], ['İK İşlemleri']],
    ['HR', ['Panom', 'Taleplerim', 'Yönetici Paneli', 'İK İşlemleri'], []],
  ] as const)('shows the %s menu', (role, visible, hidden) => {
    renderWithAuth(<App />, { auth: { user: makeUser({ role }) } })

    for (const label of visible) {
      expect(screen.getByRole('link', { name: label })).toBeInTheDocument()
    }
    for (const label of hidden) {
      expect(screen.queryByRole('link', { name: label })).not.toBeInTheDocument()
    }
  })

  it('blocks an employee who opens the HR page by URL', () => {
    renderWithAuth(<App />, { auth: { user: makeUser({ role: 'EMPLOYEE' }) }, path: '/ik' })

    expect(screen.getByText('Erişim engellendi')).toBeInTheDocument()
    expect(screen.queryByRole('heading', { name: 'İK İşlemleri' })).not.toBeInTheDocument()
  })

  it('lets a manager open the manager panel but not the HR page', () => {
    const user = makeUser({ role: 'MANAGER' })

    const panel = renderWithAuth(<App />, { auth: { user }, path: '/yonetim' })
    expect(screen.getByRole('heading', { name: 'Yönetici Paneli' })).toBeInTheDocument()
    panel.unmount()

    renderWithAuth(<App />, { auth: { user }, path: '/ik' })
    expect(screen.getByText('Erişim engellendi')).toBeInTheDocument()
  })
})

import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { Navigate, Route, Routes } from 'react-router-dom'
import { describe, expect, it, vi } from 'vitest'
import { ApiError } from '../api/client'
import type { AuthState } from '../auth/AuthContext'
import { makeUser, renderWithAuth } from '../test/utils'
import { LoginPage } from './LoginPage'

function renderLogin(login: AuthState['login'], path = '/login') {
  return renderWithAuth(
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/" element={<p>ana sayfa</p>} />
      {/* Simulates RequireAuth bouncing an anonymous visitor of /talepler to the login page. */}
      <Route
        path="/korumali"
        element={<Navigate to="/login" replace state={{ from: '/talepler' }} />}
      />
      <Route path="/talepler" element={<p>talepler sayfası</p>} />
    </Routes>,
    { auth: { login }, path },
  )
}

async function fillAndSubmit(email: string, password: string) {
  const user = userEvent.setup()
  await user.type(screen.getByLabelText('E-posta'), email)
  await user.type(screen.getByLabelText('Parola'), password)
  await user.click(screen.getByRole('button', { name: 'Giriş yap' }))
}

describe('LoginPage', () => {
  it('calls login with trimmed email and goes to the home page', async () => {
    const login = vi.fn<AuthState['login']>().mockResolvedValue(makeUser())
    renderLogin(login)

    await fillAndSubmit('  ali@example.com ', 'Secret-123')

    expect(login).toHaveBeenCalledWith('ali@example.com', 'Secret-123')
    expect(await screen.findByText('ana sayfa')).toBeInTheDocument()
  })

  it('returns to the page the user originally asked for', async () => {
    renderLogin(vi.fn<AuthState['login']>().mockResolvedValue(makeUser()), '/korumali')

    await fillAndSubmit('ali@example.com', 'Secret-123')

    expect(await screen.findByText('talepler sayfası')).toBeInTheDocument()
  })

  it('shows the API error message and stays on the page', async () => {
    const login = vi
      .fn<AuthState['login']>()
      .mockRejectedValue(new ApiError(401, 'E-posta veya parola hatalı.', 'invalid_credentials'))
    renderLogin(login)

    await fillAndSubmit('ali@example.com', 'wrong')

    expect(await screen.findByRole('alert')).toHaveTextContent('E-posta veya parola hatalı.')
    expect(screen.queryByText('ana sayfa')).not.toBeInTheDocument()
  })

  it('shows a generic message when the server is unreachable', async () => {
    renderLogin(vi.fn<AuthState['login']>().mockRejectedValue(new TypeError('Failed to fetch')))

    await fillAndSubmit('ali@example.com', 'x')

    expect(await screen.findByRole('alert')).toHaveTextContent('Sunucuya ulaşılamadı.')
  })
})

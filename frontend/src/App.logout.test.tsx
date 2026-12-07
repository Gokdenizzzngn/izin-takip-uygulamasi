import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { screen } from '@testing-library/react'
import { render } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { useState } from 'react'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, describe, expect, it, vi } from 'vitest'
import App from './App'
import type { User } from './api/types'
import { AuthContext } from './auth/AuthContext'
import { baseHandlers, makeUser, mockApi } from './test/utils'

/** Auth state that really changes, so a logout → login by someone else can be simulated. */
function StatefulAuth({ first, next }: { first: User; next: User }) {
  const [user, setUser] = useState<User | null>(first)
  const value = {
    user,
    loading: false,
    login: async () => {
      setUser(next)
      return next
    },
    logout: () => setUser(null),
  }
  return (
    <AuthContext.Provider value={value}>
      <App />
    </AuthContext.Provider>
  )
}

describe('logout', () => {
  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it('does not send the next user to the page the previous user was on', async () => {
    mockApi(baseHandlers)
    render(
      <QueryClientProvider client={new QueryClient()}>
        <MemoryRouter initialEntries={['/ik']}>
          <StatefulAuth
            first={makeUser({ role: 'HR', full_name: 'Ayşe İK' })}
            next={makeUser({ role: 'EMPLOYEE', full_name: 'Ali Çelik' })}
          />
        </MemoryRouter>
      </QueryClientProvider>,
    )
    expect(screen.getByRole('heading', { name: 'İK İşlemleri' })).toBeInTheDocument()

    await userEvent.click(screen.getByRole('button', { name: 'Çıkış' }))
    await userEvent.type(screen.getByLabelText('E-posta'), 'ali@example.com')
    await userEvent.type(screen.getByLabelText('Parola'), 'x')
    await userEvent.click(screen.getByRole('button', { name: 'Giriş yap' }))

    expect(
      await screen.findByRole('heading', { name: /Hoş geldiniz, Ali Çelik/ }),
    ).toBeInTheDocument()
    expect(screen.queryByText('Erişim engellendi')).not.toBeInTheDocument()
  })
})

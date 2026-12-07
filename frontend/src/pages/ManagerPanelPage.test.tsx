import { screen, within } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { apiAdvance, apiLeave } from '../test/fixtures'
import { baseHandlers, emptyBalance, makeUser, mockApi, renderWithAuth } from '../test/utils'
import { ManagerPanelPage } from './ManagerPanelPage'

const can = { can_decide: true, can_cancel: false }

describe('ManagerPanelPage', () => {
  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it('lists actionable leave and advance requests, summary and team balances', async () => {
    const api = mockApi({
      ...baseHandlers,
      'GET /api/leave-requests': [apiLeave({ id: 1, actions: can })],
      'GET /api/advance-requests': [
        apiAdvance({
          id: 2,
          user: { id: 6, full_name: 'Elif Şahin', email: 'e@example.com' },
          actions: can,
        }),
      ],
      'GET /api/dashboard/summary': {
        ...(baseHandlers['GET /api/dashboard/summary'] as object),
        actionable_count: 2,
        on_leave_today: [
          {
            user: { id: 7, full_name: 'Can Arslan', email: 'c@example.com' },
            leave_type: 'ANNUAL',
            start_date: '2026-12-07',
            end_date: '2026-12-08',
          },
        ],
      },
      'GET /api/team': [
        {
          user: { id: 5, full_name: 'Ali Çelik', email: 'ali@example.com' },
          role: 'EMPLOYEE',
          hire_date: '2023-06-15',
          balance: { ...emptyBalance, remaining: 41, available: 39, service_years: 3 },
        },
      ],
    })
    renderWithAuth(<ManagerPanelPage />, { auth: { user: makeUser({ role: 'MANAGER' }) } })

    expect(await screen.findByTestId('request-leave-1')).toBeInTheDocument()
    expect(screen.getByTestId('request-advance-2')).toHaveTextContent('Elif Şahin')
    expect(screen.getByTestId('actionable-count')).toHaveTextContent('2')
    expect(screen.getByText('Can Arslan')).toBeInTheDocument()
    const teamTable = screen.getByRole('heading', { name: /Ekibim/ }).parentElement!
    expect(within(teamTable).getByText('39')).toBeInTheDocument()
    expect(within(teamTable).getByRole('columnheader', { name: 'Kalan' })).toBeInTheDocument()
    expect(within(teamTable).getByText('41')).toBeInTheDocument() // remaining (SPEC §7)

    const leaveCall = api.mock.calls.find(([u]) => String(u).startsWith('/api/leave-requests'))
    expect(String(leaveCall?.[0])).toContain('scope=actionable')
  })

  it('explains the HR step to HR users', async () => {
    mockApi(baseHandlers)
    renderWithAuth(<ManagerPanelPage />, { auth: { user: makeUser({ role: 'HR' }) } })

    expect(await screen.findByText(/son karar sizde/)).toBeInTheDocument()
    expect(await screen.findByText('Bekleyen talep yok.')).toBeInTheDocument()
  })
})

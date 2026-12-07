import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { apiLeave } from '../test/fixtures'
import { baseHandlers, mockApi, renderWithAuth } from '../test/utils'
import { MyRequestsPage } from './MyRequestsPage'

describe('MyRequestsPage', () => {
  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it('filters my requests by status (SPEC §7)', async () => {
    mockApi({
      ...baseHandlers,
      'GET /api/leave-requests': [
        apiLeave({ id: 1, status: 'APPROVED' }),
        apiLeave({ id: 2, status: 'REJECTED' }),
        apiLeave({ id: 3, status: 'PENDING_HR' }),
      ],
    })
    renderWithAuth(<MyRequestsPage />)
    await screen.findByTestId('request-leave-1')

    await userEvent.selectOptions(screen.getByLabelText('Durum'), 'REJECTED')

    expect(screen.getByTestId('request-leave-2')).toBeInTheDocument()
    expect(screen.queryByTestId('request-leave-1')).not.toBeInTheDocument()
    expect(screen.queryByTestId('request-leave-3')).not.toBeInTheDocument()

    await userEvent.selectOptions(screen.getByLabelText('Durum'), 'PENDING')
    expect(screen.getByTestId('request-leave-3')).toBeInTheDocument() // any pending step
    expect(screen.queryByTestId('request-leave-2')).not.toBeInTheDocument()
  })
})

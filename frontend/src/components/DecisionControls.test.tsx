import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { callsTo, jsonResponse, mockApi, renderWithAuth } from '../test/utils'
import { DecisionControls } from './DecisionControls'

describe('DecisionControls', () => {
  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it('approves without a note', async () => {
    const api = mockApi({ 'POST /api/leave-requests/7/approve': {} })
    renderWithAuth(<DecisionControls kind="leave" id={7} />)

    await userEvent.click(screen.getByRole('button', { name: 'Onayla' }))

    expect(callsTo(api, 'POST /api/leave-requests/7/approve')[0].body).toEqual({ note: null })
  })

  it('requires a reason before rejecting and sends it trimmed', async () => {
    const api = mockApi({ 'POST /api/advance-requests/3/reject': {} })
    renderWithAuth(<DecisionControls kind="advance" id={3} />)

    await userEvent.click(screen.getByRole('button', { name: 'Reddet…' }))
    const reject = screen.getByRole('button', { name: 'Reddet' })
    expect(reject).toBeDisabled()
    // Same limit as the API (ShortText), so an over-long note cannot even be typed.
    expect(screen.getByLabelText('Red gerekçesi')).toHaveAttribute('maxLength', '1000')

    await userEvent.type(screen.getByLabelText('Red gerekçesi'), '   ')
    expect(reject).toBeDisabled() // whitespace is not a reason

    await userEvent.type(screen.getByLabelText('Red gerekçesi'), 'Bütçe yok  ')
    await userEvent.click(reject)

    expect(callsTo(api, 'POST /api/advance-requests/3/reject')[0].body).toEqual({
      note: 'Bütçe yok',
    })
  })

  it('shows the server error, e.g. when someone else decided first', async () => {
    mockApi({
      'POST /api/leave-requests/7/approve': jsonResponse(
        { detail: { code: 'request_closed', message: 'Bu talep sonuçlanmış, karar verilemez.' } },
        409,
      ),
    })
    renderWithAuth(<DecisionControls kind="leave" id={7} />)

    await userEvent.click(screen.getByRole('button', { name: 'Onayla' }))

    expect(await screen.findByRole('alert')).toHaveTextContent('Bu talep sonuçlanmış')
  })
})

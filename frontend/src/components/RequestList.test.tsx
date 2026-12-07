import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { advance, leave } from '../test/fixtures'
import { callsTo, mockApi, renderWithAuth } from '../test/utils'
import { RequestList } from './RequestList'

describe('RequestList', () => {
  afterEach(() => {
    vi.unstubAllGlobals()
    vi.restoreAllMocks()
  })

  it('shows buttons only for what the API says the viewer may do', () => {
    mockApi({})
    renderWithAuth(
      <RequestList
        requests={[
          leave({ id: 1, actions: { can_decide: true, can_cancel: false } }),
          leave({ id: 2, actions: { can_decide: false, can_cancel: true } }),
          leave({ id: 3, status: 'APPROVED', actions: { can_decide: false, can_cancel: false } }),
        ]}
      />,
    )

    const row1 = within(screen.getByTestId('request-leave-1'))
    expect(row1.getByRole('button', { name: 'Onayla' })).toBeInTheDocument()
    expect(row1.queryByRole('button', { name: 'İptal et' })).not.toBeInTheDocument()

    const row2 = within(screen.getByTestId('request-leave-2'))
    expect(row2.getByRole('button', { name: 'İptal et' })).toBeInTheDocument()
    expect(row2.queryByRole('button', { name: 'Onayla' })).not.toBeInTheDocument()

    expect(within(screen.getByTestId('request-leave-3')).queryAllByRole('button')).toHaveLength(0)
  })

  it('renders leave and advance details, status and decision history', () => {
    mockApi({})
    renderWithAuth(
      <RequestList
        showOwner
        requests={[
          leave({
            status: 'REJECTED',
            manager_decided_by: { id: 9, full_name: 'Mehmet Kaya', email: 'm@example.com' },
            manager_note: 'Yoğun dönem',
          }),
          advance(),
        ]}
      />,
    )

    expect(screen.getByText('Yıllık izin')).toBeInTheDocument()
    expect(screen.getByText(/5 iş günü/)).toBeInTheDocument()
    expect(screen.getByText('Reddedildi')).toBeInTheDocument()
    expect(screen.getByText('Yönetici: Mehmet Kaya — “Yoğun dönem”')).toBeInTheDocument()
    expect(screen.getByText(/2\.500,50/)).toBeInTheDocument()
    expect(screen.getAllByText('Ali Çelik')).toHaveLength(2) // owner column
  })

  it('cancels after confirmation using the right endpoint', async () => {
    const api = mockApi({ 'POST /api/advance-requests/2/cancel': {} })
    vi.spyOn(window, 'confirm').mockReturnValue(true)
    renderWithAuth(
      <RequestList requests={[advance({ actions: { can_decide: false, can_cancel: true } })]} />,
    )

    await userEvent.click(screen.getByRole('button', { name: 'İptal et' }))

    expect(callsTo(api, 'POST /api/advance-requests/2/cancel')).toHaveLength(1)
  })

  it('does not cancel when the user dismisses the confirmation', async () => {
    const api = mockApi({})
    vi.spyOn(window, 'confirm').mockReturnValue(false)
    renderWithAuth(
      <RequestList requests={[leave({ actions: { can_decide: false, can_cancel: true } })]} />,
    )

    await userEvent.click(screen.getByRole('button', { name: 'İptal et' }))

    expect(api).not.toHaveBeenCalled()
  })

  it('shows the empty text', () => {
    renderWithAuth(<RequestList requests={[]} emptyText="Bekleyen talep yok." />)
    expect(screen.getByText('Bekleyen talep yok.')).toBeInTheDocument()
  })
})

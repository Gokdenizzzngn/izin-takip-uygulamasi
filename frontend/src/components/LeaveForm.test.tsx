import { fireEvent, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { apiLeave } from '../test/fixtures'
import { callsTo, jsonResponse, mockApi, renderWithAuth } from '../test/utils'
import { LeaveForm } from './LeaveForm'

function setDates(start: string, end: string) {
  // Native date inputs: set the value directly (user-event cannot type into them reliably).
  fireEvent.change(screen.getByLabelText('Başlangıç'), { target: { value: start } })
  fireEvent.change(screen.getByLabelText('Bitiş'), { target: { value: end } })
}

describe('LeaveForm', () => {
  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it('shows the working days calculated by the server and the available balance', async () => {
    const api = mockApi({ 'GET /api/leave-requests/preview': { working_days: 4 } })
    renderWithAuth(<LeaveForm available={10} />)

    setDates('2026-12-14', '2026-12-18')

    expect(await screen.findByTestId('working-days')).toHaveTextContent('4 iş günü')
    expect(screen.getByText(/kullanılabilir: 10 gün/)).toBeInTheDocument()
    const { url } = callsTo(api, 'GET /api/leave-requests/preview')[0]
    expect(url.searchParams.get('start_date')).toBe('2026-12-14')
    expect(url.searchParams.get('end_date')).toBe('2026-12-18')
  })

  it('warns when annual leave exceeds the available balance', async () => {
    mockApi({ 'GET /api/leave-requests/preview': { working_days: 5 } })
    renderWithAuth(<LeaveForm available={3} />)

    setDates('2026-12-14', '2026-12-18')

    expect(await screen.findByText(/kullanılabilir bakiyenizi aşıyor/)).toBeInTheDocument()
  })

  it('does not warn about balance for excuse leave and asks for a reason', async () => {
    mockApi({ 'GET /api/leave-requests/preview': { working_days: 5 } })
    renderWithAuth(<LeaveForm available={0} />)

    await userEvent.selectOptions(screen.getByLabelText('İzin türü'), 'EXCUSE')
    setDates('2026-12-14', '2026-12-18')

    await screen.findByTestId('working-days')
    expect(screen.queryByText(/bakiyenizi aşıyor/)).not.toBeInTheDocument()
    expect(screen.getByLabelText(/Açıklama \(zorunlu\)/)).toBeRequired()
  })

  it('submits the request and shows a confirmation', async () => {
    const api = mockApi({
      'GET /api/leave-requests/preview': { working_days: 5 },
      'POST /api/leave-requests': jsonResponse(apiLeave(), 201),
    })
    renderWithAuth(<LeaveForm available={10} />)

    setDates('2026-12-14', '2026-12-18')
    await userEvent.type(screen.getByLabelText(/Açıklama/), '  Tatil  ')
    await userEvent.click(screen.getByRole('button', { name: 'Talep oluştur' }))

    expect(await screen.findByText('İzin talebiniz oluşturuldu.')).toBeInTheDocument()
    expect(callsTo(api, 'POST /api/leave-requests')[0].body).toEqual({
      leave_type: 'ANNUAL',
      start_date: '2026-12-14',
      end_date: '2026-12-18',
      reason: 'Tatil',
    })
  })

  it('shows the business rule error returned by the API', async () => {
    mockApi({
      'GET /api/leave-requests/preview': { working_days: 5 },
      'POST /api/leave-requests': jsonResponse(
        {
          detail: {
            code: 'overlapping_request',
            message: 'Bu tarihlerle çakışan başka bir izin talebiniz var.',
          },
        },
        409,
      ),
    })
    renderWithAuth(<LeaveForm available={10} />)

    setDates('2026-12-14', '2026-12-18')
    await userEvent.click(screen.getByRole('button', { name: 'Talep oluştur' }))

    expect(await screen.findByRole('alert')).toHaveTextContent('çakışan başka bir izin')
  })

  it('cannot submit a range without working days', async () => {
    mockApi({ 'GET /api/leave-requests/preview': { working_days: 0 } })
    renderWithAuth(<LeaveForm available={10} />)

    setDates('2026-12-19', '2026-12-20')

    expect(await screen.findByTestId('working-days')).toHaveTextContent('0 iş günü')
    expect(screen.getByRole('button', { name: 'Talep oluştur' })).toBeDisabled()
  })
})

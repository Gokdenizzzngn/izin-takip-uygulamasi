import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { SystemStatus } from './SystemStatus'

function renderWithClient() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  return render(
    <QueryClientProvider client={client}>
      <SystemStatus />
    </QueryClientProvider>,
  )
}

describe('SystemStatus', () => {
  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it('shows backend and database status from /api/health', async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValue(
        new Response(JSON.stringify({ status: 'ok', database: 'ok' }), { status: 200 }),
      )
    vi.stubGlobal('fetch', fetchMock)

    renderWithClient()

    expect(await screen.findByText('backend ok, veritabanı ok')).toBeInTheDocument()
    expect(fetchMock).toHaveBeenCalledWith('/api/health', expect.anything())
  })

  it('shows a connection error when the API fails', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response('{}', { status: 500 })))

    renderWithClient()

    expect(await screen.findByText('bağlantı hatası')).toBeInTheDocument()
  })
})

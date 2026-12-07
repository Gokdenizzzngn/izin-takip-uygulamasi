import { fireEvent, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'
import type { UserAdmin } from '../../api/types'
import { callsTo, jsonResponse, mockApi, renderWithAuth } from '../../test/utils'
import { UsersAdmin } from './UsersAdmin'

function u(id: number, full_name: string, role: UserAdmin['role'], extra: Partial<UserAdmin> = {}) {
  return {
    id,
    full_name,
    role,
    email: `${id}@example.com`,
    manager_id: null,
    manager: null,
    hire_date: '2020-01-01',
    is_active: true,
    ...extra,
  }
}

const USERS = [
  u(1, 'Ayşe İK', 'HR'),
  u(2, 'Mehmet Yönetici', 'MANAGER'),
  u(3, 'Ali Çalışan', 'EMPLOYEE', { manager_id: 2 }),
  u(4, 'Eski Yönetici', 'MANAGER', { is_active: false }),
  u(5, 'Pasif Çalışan', 'EMPLOYEE', { is_active: false, manager_id: 4 }),
]

describe('UsersAdmin', () => {
  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it('offers only active managers/HR (not the user themself) as manager', async () => {
    mockApi({ 'GET /api/users': USERS })
    renderWithAuth(<UsersAdmin />)

    const row = (await screen.findByText('Mehmet Yönetici')).closest('tr')!
    const options = within(row)
      .getAllByRole('option')
      .map((o) => o.textContent)
      .filter((t) => t?.includes('('))

    expect(options).toContain('Ayşe İK (İK)')
    expect(options.join()).not.toContain('Mehmet Yönetici') // not themself
    expect(options.join()).not.toContain('Ali Çalışan') // employees cannot manage
    expect(options.join()).not.toContain('Eski Yönetici') // inactive
  })

  it('shows a current manager who can no longer be chosen instead of pretending there is none', async () => {
    mockApi({ 'GET /api/users': USERS })
    renderWithAuth(<UsersAdmin />)

    const row = (await screen.findByText('Pasif Çalışan')).closest('tr')!
    const managerSelect = within(row).getAllByRole('combobox')[1] as HTMLSelectElement
    expect(managerSelect.value).toBe('4')
    expect(managerSelect.selectedOptions[0].textContent).toBe('Eski Yönetici (pasif)')
  })

  it('sends a manager change and shows the API rejection', async () => {
    const api = mockApi({
      'GET /api/users': USERS,
      'PATCH /api/users/2': jsonResponse(
        {
          detail: {
            code: 'manager_cycle',
            message: 'Bu atama yönetici zincirinde döngü oluşturur.',
          },
        },
        422,
      ),
    })
    renderWithAuth(<UsersAdmin />)

    const row = (await screen.findByText('Mehmet Yönetici')).closest('tr')!
    const managerSelect = within(row).getAllByRole('combobox')[1]
    await userEvent.selectOptions(managerSelect, '1')

    expect(callsTo(api, 'PATCH /api/users/2')[0].body).toEqual({ manager_id: 1 })
    expect(await within(row).findByRole('alert')).toHaveTextContent('döngü')
  })

  it('lets HR correct a hire date, which drives seniority (SPEC §7)', async () => {
    const api = mockApi({
      'GET /api/users': USERS,
      'PATCH /api/users/3': u(3, 'Ali Çalışan', 'EMPLOYEE', { hire_date: '2019-04-01' }),
    })
    renderWithAuth(<UsersAdmin />)

    const input = await screen.findByLabelText('Ali Çalışan işe giriş tarihi')
    expect(input).toHaveValue('2020-01-01')
    fireEvent.change(input, { target: { value: '2019-04-01' } })

    await waitFor(() => expect(callsTo(api, 'PATCH /api/users/3')).toHaveLength(1))
    expect(callsTo(api, 'PATCH /api/users/3')[0].body).toEqual({ hire_date: '2019-04-01' })
  })

  it('creates a user with the form values', async () => {
    const api = mockApi({
      'GET /api/users': USERS,
      'POST /api/users': jsonResponse(u(9, 'Yeni Kişi', 'EMPLOYEE'), 201),
    })
    renderWithAuth(<UsersAdmin />)

    await screen.findByText('Ali Çalışan')
    const form = screen.getByRole('heading', { name: 'Yeni kullanıcı' }).closest('form')!
    const f = within(form)
    await userEvent.type(f.getByLabelText('Ad soyad'), 'Yeni Kişi')
    await userEvent.type(f.getByLabelText('E-posta'), 'yeni@example.com')
    await userEvent.type(f.getByLabelText(/Geçici parola/), 'Guclu-Parola-1')
    const hire = f.getByLabelText('İşe giriş') as HTMLInputElement
    await userEvent.clear(hire)
    await userEvent.type(hire, '2025-03-01')
    await userEvent.selectOptions(f.getByLabelText('Yönetici'), '2')
    await userEvent.click(f.getByRole('button', { name: 'Oluştur' }))

    expect(await f.findByText('Kullanıcı oluşturuldu.')).toBeInTheDocument()
    expect(callsTo(api, 'POST /api/users')[0].body).toEqual({
      email: 'yeni@example.com',
      full_name: 'Yeni Kişi',
      password: 'Guclu-Parola-1',
      role: 'EMPLOYEE',
      manager_id: 2,
      hire_date: '2025-03-01',
    })
  })
})

import { apiFetch } from './client'
import type {
  Adjustment,
  AdvanceRequest,
  Balance,
  DashboardSummary,
  Holiday,
  LeaveRequest,
  LeaveType,
  RequestStatus,
  Role,
  Scope,
  TeamMember,
  UserAdmin,
} from './types'

export type RequestKind = 'leave' | 'advance'
const BASE: Record<RequestKind, string> = { leave: '/leave-requests', advance: '/advance-requests' }

function json(body: unknown): RequestInit {
  return { method: 'POST', body: JSON.stringify(body) }
}

function query(params: Record<string, string | number | undefined>): string {
  const q = new URLSearchParams()
  for (const [k, v] of Object.entries(params)) if (v !== undefined && v !== '') q.set(k, String(v))
  const s = q.toString()
  return s ? `?${s}` : ''
}

// The API returns two request shapes; tag them so one table can render both.
const tagLeave = (r: Omit<LeaveRequest, 'kind'>): LeaveRequest => ({ ...r, kind: 'leave' })
const tagAdvance = (r: Omit<AdvanceRequest, 'kind'>): AdvanceRequest => ({ ...r, kind: 'advance' })

export const api = {
  myBalance: () => apiFetch<Balance>('/me/balance'),

  leaveRequests: async (scope: Scope, status?: RequestStatus) =>
    (
      await apiFetch<Omit<LeaveRequest, 'kind'>[]>(`/leave-requests${query({ scope, status })}`)
    ).map(tagLeave),
  advanceRequests: async (scope: Scope, status?: RequestStatus) =>
    (
      await apiFetch<Omit<AdvanceRequest, 'kind'>[]>(`/advance-requests${query({ scope, status })}`)
    ).map(tagAdvance),

  previewLeave: (start_date: string, end_date: string) =>
    apiFetch<{ working_days: number }>(`/leave-requests/preview${query({ start_date, end_date })}`),
  createLeave: async (body: {
    leave_type: LeaveType
    start_date: string
    end_date: string
    reason: string | null
  }) => tagLeave(await apiFetch('/leave-requests', json(body))),
  createAdvance: async (body: { amount: string; reason: string }) =>
    tagAdvance(await apiFetch('/advance-requests', json(body))),

  decide: (kind: RequestKind, id: number, approve: boolean, note: string | null) =>
    apiFetch(`${BASE[kind]}/${id}/${approve ? 'approve' : 'reject'}`, json({ note })),
  cancel: (kind: RequestKind, id: number) =>
    apiFetch(`${BASE[kind]}/${id}/cancel`, { method: 'POST' }),

  team: () => apiFetch<TeamMember[]>('/team'),
  dashboard: () => apiFetch<DashboardSummary>('/dashboard/summary'),

  users: () => apiFetch<UserAdmin[]>('/users'),
  createUser: (body: {
    email: string
    full_name: string
    password: string
    role: Role
    manager_id: number | null
    hire_date: string
  }) => apiFetch<UserAdmin>('/users', json(body)),
  updateUser: (id: number, body: Partial<Omit<UserAdmin, 'id' | 'manager'>>) =>
    apiFetch<UserAdmin>(`/users/${id}`, { method: 'PATCH', body: JSON.stringify(body) }),
  userBalance: (id: number) => apiFetch<Balance>(`/users/${id}/balance`),
  adjustments: (id: number) => apiFetch<Adjustment[]>(`/users/${id}/balance-adjustments`),
  addAdjustment: (id: number, body: { days: number; note: string }) =>
    apiFetch<Adjustment>(`/users/${id}/balance-adjustments`, json(body)),

  holidays: (year?: number) => apiFetch<Holiday[]>(`/holidays${query({ year })}`),
  addHoliday: (body: { date: string; name: string }) => apiFetch<Holiday>('/holidays', json(body)),
  deleteHoliday: (id: number) => apiFetch<null>(`/holidays/${id}`, { method: 'DELETE' }),
}

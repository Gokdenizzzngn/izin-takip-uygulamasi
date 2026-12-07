import type { AdvanceRequest, LeaveRequest } from '../api/types'

const base = {
  user: { id: 5, full_name: 'Ali Çelik', email: 'ali@example.com' },
  status: 'PENDING_MANAGER' as const,
  manager_decided_by: null,
  manager_decided_at: null,
  manager_note: null,
  hr_decided_by: null,
  hr_decided_at: null,
  hr_note: null,
  cancelled_at: null,
  created_at: '2026-12-07T10:00:00Z',
  actions: { can_decide: false, can_cancel: false },
}

/** API-shaped (untagged) leave request. */
export function apiLeave(overrides: Partial<LeaveRequest> = {}): Omit<LeaveRequest, 'kind'> {
  return {
    ...base,
    id: 1,
    leave_type: 'ANNUAL',
    start_date: '2026-12-14',
    end_date: '2026-12-18',
    working_days: 5,
    reason: null,
    ...overrides,
  }
}

export function apiAdvance(overrides: Partial<AdvanceRequest> = {}): Omit<AdvanceRequest, 'kind'> {
  return {
    ...base,
    id: 2,
    amount: '2500.50',
    currency: 'TRY',
    reason: 'Kira',
    ...overrides,
  }
}

export const leave = (o: Partial<LeaveRequest> = {}): LeaveRequest => ({
  ...apiLeave(o),
  kind: 'leave',
})

export const advance = (o: Partial<AdvanceRequest> = {}): AdvanceRequest => ({
  ...apiAdvance(o),
  kind: 'advance',
})

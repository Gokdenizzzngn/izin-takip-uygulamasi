export type Role = 'EMPLOYEE' | 'MANAGER' | 'HR'
export type LeaveType = 'ANNUAL' | 'EXCUSE' | 'UNPAID'
export type RequestStatus = 'PENDING_MANAGER' | 'PENDING_HR' | 'APPROVED' | 'REJECTED' | 'CANCELLED'
export type Scope = 'mine' | 'team' | 'actionable' | 'all'

export const ROLE_LABELS: Record<Role, string> = {
  EMPLOYEE: 'Çalışan',
  MANAGER: 'Yönetici',
  HR: 'İK',
}

export const LEAVE_TYPE_LABELS: Record<LeaveType, string> = {
  ANNUAL: 'Yıllık izin',
  EXCUSE: 'Mazeret izni',
  UNPAID: 'Ücretsiz izin',
}

export const STATUS_LABELS: Record<RequestStatus, string> = {
  PENDING_MANAGER: 'Yönetici onayı bekliyor',
  PENDING_HR: 'İK onayı bekliyor',
  APPROVED: 'Onaylandı',
  REJECTED: 'Reddedildi',
  CANCELLED: 'İptal edildi',
}

export type User = {
  id: number
  email: string
  full_name: string
  role: Role
  manager_id: number | null
  hire_date: string
  is_active: boolean
}

export type UserBrief = Pick<User, 'id' | 'full_name' | 'email'>

export type UserAdmin = User & { manager: UserBrief | null }

export type TokenResponse = {
  access_token: string
  token_type: string
  user: User
}

export type Balance = {
  earned: number
  adjustment: number
  used: number
  pending: number
  remaining: number
  available: number
  service_years: number
}

export type RequestActions = { can_decide: boolean; can_cancel: boolean }

type RequestBase = {
  id: number
  user: UserBrief
  status: RequestStatus
  manager_decided_by: UserBrief | null
  manager_decided_at: string | null
  manager_note: string | null
  hr_decided_by: UserBrief | null
  hr_decided_at: string | null
  hr_note: string | null
  cancelled_at: string | null
  created_at: string
  actions: RequestActions
}

export type LeaveRequest = RequestBase & {
  kind: 'leave'
  leave_type: LeaveType
  start_date: string
  end_date: string
  working_days: number
  reason: string | null
}

export type AdvanceRequest = RequestBase & {
  kind: 'advance'
  /** Decimal serialized as a string by the API, e.g. "2500.50". */
  amount: string
  currency: string
  reason: string
}

export type AnyRequest = LeaveRequest | AdvanceRequest

export type TeamMember = {
  user: UserBrief
  role: Role
  hire_date: string
  balance: Balance
}

export type OnLeave = {
  user: UserBrief
  leave_type: LeaveType
  start_date: string
  end_date: string
}

export type DashboardSummary = {
  actionable_count: number
  pending_leave_count: number
  pending_advance_count: number
  pending_advance_total: string
  approved_leave_days_this_month: number
  on_leave_today: OnLeave[]
  on_leave_this_week: OnLeave[]
}

export type Holiday = { id: number; date: string; name: string }

export type Adjustment = {
  id: number
  days: number
  note: string
  created_by: UserBrief | null
  created_at: string
}

export type Role = 'EMPLOYEE' | 'MANAGER' | 'HR'

export const ROLE_LABELS: Record<Role, string> = {
  EMPLOYEE: 'Çalışan',
  MANAGER: 'Yönetici',
  HR: 'İK',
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

export type TokenResponse = {
  access_token: string
  token_type: string
  user: User
}

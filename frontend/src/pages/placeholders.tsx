import { ROLE_LABELS } from '../api/types'
import { useAuth } from '../auth/AuthContext'

// Temporary pages; filled in during phase 6 (UI).

export function DashboardPage() {
  const { user } = useAuth()
  return (
    <section>
      <h2>Hoş geldiniz, {user?.full_name}</h2>
      <p>Rolünüz: {user && ROLE_LABELS[user.role]}</p>
    </section>
  )
}

export function MyRequestsPage() {
  return <h2>Taleplerim</h2>
}

export function ManagerPanelPage() {
  return <h2>Yönetici Paneli</h2>
}

export function HrPage() {
  return <h2>İK İşlemleri</h2>
}

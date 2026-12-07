import type { ReactNode } from 'react'
import { Navigate, useLocation } from 'react-router-dom'
import type { Role } from '../api/types'
import { useAuth } from './AuthContext'

type Props = {
  children: ReactNode
  /** If given, only these roles may see the page. UI convenience only: the API enforces it too. */
  roles?: Role[]
}

export function RequireAuth({ children, roles }: Props) {
  const { user, loading } = useAuth()
  const location = useLocation()

  if (loading) return <p className="muted">Yükleniyor…</p>
  if (!user) return <Navigate to="/login" replace state={{ from: location.pathname }} />
  if (roles && !roles.includes(user.role)) {
    return (
      <section>
        <h2>Erişim engellendi</h2>
        <p>Bu sayfayı görüntüleme yetkiniz yok.</p>
      </section>
    )
  }
  return <>{children}</>
}

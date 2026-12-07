import { startTransition } from 'react'
import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import { ROLE_LABELS, type Role } from '../api/types'
import { useAuth } from '../auth/AuthContext'
import { SystemStatus } from './SystemStatus'

type NavItem = { to: string; label: string; roles?: Role[] }

const NAV_ITEMS: NavItem[] = [
  { to: '/', label: 'Panom' },
  { to: '/talepler', label: 'Taleplerim' },
  { to: '/yonetim', label: 'Yönetici Paneli', roles: ['MANAGER', 'HR'] },
  { to: '/ik', label: 'İK İşlemleri', roles: ['HR'] },
]

export function Layout() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  if (!user) return null

  function onLogout() {
    // Go to the login page without a "return to" path: otherwise the next person to sign in
    // would land on the page the previous user was on (possibly one they may not open).
    // Same transition as the router's own update, so no render sees "no user, old page"
    // (which would make RequireAuth remember that page).
    startTransition(() => {
      logout()
      navigate('/login', { replace: true })
    })
  }
  const items = NAV_ITEMS.filter((item) => !item.roles || item.roles.includes(user.role))

  return (
    <>
      <header className="topbar">
        <strong>İzin Takip</strong>
        <nav>
          {items.map((item) => (
            <NavLink key={item.to} to={item.to} end={item.to === '/'}>
              {item.label}
            </NavLink>
          ))}
        </nav>
        <span className="user">
          {user.full_name} · {ROLE_LABELS[user.role]}
        </span>
        <button type="button" onClick={onLogout}>
          Çıkış
        </button>
      </header>
      <main>
        <Outlet />
      </main>
      <footer>
        <SystemStatus />
      </footer>
    </>
  )
}

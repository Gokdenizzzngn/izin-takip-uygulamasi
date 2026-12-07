import { NavLink, Outlet } from 'react-router-dom'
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
  if (!user) return null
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
        <button type="button" onClick={logout}>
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

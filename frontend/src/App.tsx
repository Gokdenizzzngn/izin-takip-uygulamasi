import { Route, Routes } from 'react-router-dom'
import { RequireAuth } from './auth/RequireAuth'
import { Layout } from './components/Layout'
import { LoginPage } from './pages/LoginPage'
import { DashboardPage, HrPage, ManagerPanelPage, MyRequestsPage } from './pages/placeholders'

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route
        element={
          <RequireAuth>
            <Layout />
          </RequireAuth>
        }
      >
        <Route index element={<DashboardPage />} />
        <Route path="talepler" element={<MyRequestsPage />} />
        <Route
          path="yonetim"
          element={
            <RequireAuth roles={['MANAGER', 'HR']}>
              <ManagerPanelPage />
            </RequireAuth>
          }
        />
        <Route
          path="ik"
          element={
            <RequireAuth roles={['HR']}>
              <HrPage />
            </RequireAuth>
          }
        />
        <Route path="*" element={<p>Sayfa bulunamadı.</p>} />
      </Route>
    </Routes>
  )
}

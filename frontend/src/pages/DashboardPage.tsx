import { Link } from 'react-router-dom'
import { useAdvanceRequests, useLeaveRequests, useMyBalance } from '../api/queries'
import { ROLE_LABELS } from '../api/types'
import { useAuth } from '../auth/AuthContext'
import { BalanceCard } from '../components/BalanceCard'
import { RequestList } from '../components/RequestList'
import { ErrorText, Loading } from '../components/common'
import { mergeRequests } from '../lib/requests'

export function DashboardPage() {
  const { user } = useAuth()
  const balance = useMyBalance()
  const leave = useLeaveRequests('mine')
  const advance = useAdvanceRequests('mine')
  const recent = mergeRequests(leave.data, advance.data).slice(0, 5)

  return (
    <section className="stack">
      <h2>
        Hoş geldiniz, {user?.full_name}{' '}
        <small className="muted">({user && ROLE_LABELS[user.role]})</small>
      </h2>
      {balance.isPending ? <Loading /> : <ErrorText error={balance.error} />}
      {balance.data && <BalanceCard balance={balance.data} />}

      <section className="card">
        <div className="row spread">
          <h3>Son taleplerim</h3>
          <Link to="/talepler">Tüm taleplerim ve yeni talep →</Link>
        </div>
        <ErrorText error={leave.error ?? advance.error} />
        {leave.isPending || advance.isPending ? (
          <Loading />
        ) : (
          <RequestList requests={recent} emptyText="Henüz talebiniz yok." />
        )}
      </section>
    </section>
  )
}

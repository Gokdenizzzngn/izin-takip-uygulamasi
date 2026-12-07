import { useAdvanceRequests, useDashboard, useLeaveRequests, useTeam } from '../api/queries'
import { LEAVE_TYPE_LABELS, ROLE_LABELS, type OnLeave } from '../api/types'
import { useAuth } from '../auth/AuthContext'
import { RequestList } from '../components/RequestList'
import { Empty, ErrorText, Loading } from '../components/common'
import { formatMoney, formatRange } from '../lib/format'
import { mergeRequests } from '../lib/requests'

function OnLeaveList({ items, empty }: { items: OnLeave[]; empty: string }) {
  if (items.length === 0) return <Empty>{empty}</Empty>
  return (
    <ul>
      {items.map((x) => (
        <li key={`${x.user.id}-${x.start_date}`}>
          <strong>{x.user.full_name}</strong> — {LEAVE_TYPE_LABELS[x.leave_type]},{' '}
          {formatRange(x.start_date, x.end_date)}
        </li>
      ))}
    </ul>
  )
}

export function ManagerPanelPage() {
  const { user } = useAuth()
  const summary = useDashboard()
  const team = useTeam()
  const leave = useLeaveRequests('actionable')
  const advance = useAdvanceRequests('actionable')
  const actionable = mergeRequests(leave.data, advance.data)
  const isHr = user?.role === 'HR'

  return (
    <section className="stack">
      <h2>Yönetici Paneli</h2>
      <ErrorText error={summary.error} />
      {summary.data && (
        <div className="cards" aria-label="Özet">
          <div className="card stat">
            <span>Kararımı bekleyen</span>
            <strong data-testid="actionable-count">{summary.data.actionable_count}</strong>
          </div>
          <div className="card stat">
            <span>{isHr ? 'Şirkette' : 'Ekibimde'} bekleyen izin</span>
            <strong>{summary.data.pending_leave_count}</strong>
          </div>
          <div className="card stat">
            <span>Bekleyen avans</span>
            <strong>
              {summary.data.pending_advance_count} ·{' '}
              {formatMoney(summary.data.pending_advance_total)}
            </strong>
          </div>
          <div className="card stat">
            <span>Bu ay onaylanan izin</span>
            <strong>{summary.data.approved_leave_days_this_month} gün</strong>
          </div>
        </div>
      )}

      <section className="card">
        <h3>Onayımı bekleyen talepler</h3>
        <p className="muted">
          {isHr
            ? 'Yönetici onayından geçmiş (veya yöneticisi olmayan) talepler için son karar sizde.'
            : 'Ekibinizin talepleri için ilk onay sizde; onayladığınız talepler İK onayına gider.'}
        </p>
        <ErrorText error={leave.error ?? advance.error} />
        {leave.isPending || advance.isPending ? (
          <Loading />
        ) : (
          <RequestList requests={actionable} showOwner emptyText="Bekleyen talep yok." />
        )}
      </section>

      {summary.data && (
        <div className="split">
          <section className="card grow">
            <h3>Bugün izinde</h3>
            <OnLeaveList items={summary.data.on_leave_today} empty="Bugün izinde kimse yok." />
          </section>
          <section className="card grow">
            <h3>Bu hafta izinde</h3>
            <OnLeaveList
              items={summary.data.on_leave_this_week}
              empty="Bu hafta izinde kimse yok."
            />
          </section>
        </div>
      )}

      <section className="card">
        <h3>{isHr ? 'Tüm çalışanlar' : 'Ekibim'} — izin bakiyeleri</h3>
        <ErrorText error={team.error} />
        {team.isPending && <Loading />}
        {team.data && team.data.length === 0 && <Empty>Size bağlı çalışan yok.</Empty>}
        {team.data && team.data.length > 0 && (
          <table>
            <thead>
              <tr>
                <th>Ad</th>
                <th>Rol</th>
                <th>Kıdem</th>
                <th>Hak edilen</th>
                <th>Kullanılan</th>
                <th>Bekleyen</th>
                <th>Kalan</th>
                <th>Kullanılabilir</th>
              </tr>
            </thead>
            <tbody>
              {team.data.map((m) => (
                <tr key={m.user.id}>
                  <td>{m.user.full_name}</td>
                  <td>{ROLE_LABELS[m.role]}</td>
                  <td>{m.balance.service_years} yıl</td>
                  <td>{m.balance.earned}</td>
                  <td>{m.balance.used}</td>
                  <td>{m.balance.pending}</td>
                  <td>{m.balance.remaining}</td>
                  <td>
                    <strong>{m.balance.available}</strong>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>
    </section>
  )
}

import { useState } from 'react'
import { useAdvanceRequests, useLeaveRequests } from '../../api/queries'
import { STATUS_LABELS, type RequestStatus } from '../../api/types'
import { mergeRequests } from '../../lib/requests'
import { RequestList } from '../RequestList'
import { ErrorText, Loading } from '../common'

type Kind = 'all' | 'leave' | 'advance'

export function AllRequests() {
  const [kind, setKind] = useState<Kind>('all')
  const [status, setStatus] = useState<RequestStatus | ''>('')
  const [search, setSearch] = useState('')
  const leave = useLeaveRequests('all', status || undefined)
  const advance = useAdvanceRequests('all', status || undefined)

  const rows = mergeRequests(
    kind !== 'advance' ? leave.data : [],
    kind !== 'leave' ? advance.data : [],
  ).filter((r) => r.user.full_name.toLocaleLowerCase('tr').includes(search.toLocaleLowerCase('tr')))

  return (
    <section className="card">
      <div className="row filters">
        <label>
          Tür
          <select value={kind} onChange={(e) => setKind(e.target.value as Kind)}>
            <option value="all">Tümü</option>
            <option value="leave">İzin</option>
            <option value="advance">Avans</option>
          </select>
        </label>
        <label>
          Durum
          <select value={status} onChange={(e) => setStatus(e.target.value as RequestStatus | '')}>
            <option value="">Tümü</option>
            {Object.entries(STATUS_LABELS).map(([value, label]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </select>
        </label>
        <label>
          Çalışan
          <input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Ad ara" />
        </label>
      </div>
      <ErrorText error={leave.error ?? advance.error} />
      {leave.isPending || advance.isPending ? (
        <Loading />
      ) : (
        <RequestList requests={rows} showOwner emptyText="Filtreye uyan talep yok." />
      )}
    </section>
  )
}

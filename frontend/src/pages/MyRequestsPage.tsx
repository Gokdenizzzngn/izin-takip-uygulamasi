import { useState } from 'react'
import { useAdvanceRequests, useLeaveRequests, useMyBalance } from '../api/queries'
import { AdvanceForm } from '../components/AdvanceForm'
import { LeaveForm } from '../components/LeaveForm'
import { RequestList } from '../components/RequestList'
import { ErrorText, Loading } from '../components/common'
import { type AnyRequest, STATUS_LABELS, type RequestStatus } from '../api/types'

type Tab = 'leave' | 'advance'
type StatusFilter = '' | 'PENDING' | RequestStatus

const STATUS_FILTERS: [StatusFilter, string][] = [
  ['', 'Tümü'],
  ['PENDING', 'Bekleyen (her adım)'],
  ['APPROVED', STATUS_LABELS.APPROVED],
  ['REJECTED', STATUS_LABELS.REJECTED],
  ['CANCELLED', STATUS_LABELS.CANCELLED],
]

function matches(r: AnyRequest, filter: StatusFilter): boolean {
  if (filter === '') return true
  if (filter === 'PENDING') return r.status === 'PENDING_MANAGER' || r.status === 'PENDING_HR'
  return r.status === filter
}

export function MyRequestsPage() {
  const [tab, setTab] = useState<Tab>('leave')
  const balance = useMyBalance()
  const leave = useLeaveRequests('mine')
  const advance = useAdvanceRequests('mine')
  const current = tab === 'leave' ? leave : advance
  const [status, setStatus] = useState<StatusFilter>('')

  return (
    <section className="stack">
      <h2>Taleplerim</h2>
      <div className="tabs" role="tablist">
        <button role="tab" aria-selected={tab === 'leave'} onClick={() => setTab('leave')}>
          İzin
        </button>
        <button role="tab" aria-selected={tab === 'advance'} onClick={() => setTab('advance')}>
          Avans
        </button>
      </div>

      <div className="split">
        {tab === 'leave' ? <LeaveForm available={balance.data?.available} /> : <AdvanceForm />}
        <section className="card grow">
          <div className="row spread">
            <h3>{tab === 'leave' ? 'İzin taleplerim' : 'Avans taleplerim'}</h3>
            <label className="inline">
              Durum
              <select value={status} onChange={(e) => setStatus(e.target.value as StatusFilter)}>
                {STATUS_FILTERS.map(([value, label]) => (
                  <option key={value} value={value}>
                    {label}
                  </option>
                ))}
              </select>
            </label>
          </div>
          <ErrorText error={current.error} />
          {current.isPending ? (
            <Loading />
          ) : (
            <RequestList
              requests={(current.data ?? []).filter((r) => matches(r, status))}
              emptyText={status ? 'Bu durumda talep yok.' : undefined}
            />
          )}
        </section>
      </div>
    </section>
  )
}

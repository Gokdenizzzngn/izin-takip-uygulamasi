import { useState } from 'react'
import { useAdvanceRequests, useLeaveRequests, useMyBalance } from '../api/queries'
import { AdvanceForm } from '../components/AdvanceForm'
import { LeaveForm } from '../components/LeaveForm'
import { RequestList } from '../components/RequestList'
import { ErrorText, Loading } from '../components/common'

type Tab = 'leave' | 'advance'

export function MyRequestsPage() {
  const [tab, setTab] = useState<Tab>('leave')
  const balance = useMyBalance()
  const leave = useLeaveRequests('mine')
  const advance = useAdvanceRequests('mine')
  const current = tab === 'leave' ? leave : advance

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
          <h3>{tab === 'leave' ? 'İzin taleplerim' : 'Avans taleplerim'}</h3>
          <ErrorText error={current.error} />
          {current.isPending ? <Loading /> : <RequestList requests={current.data ?? []} />}
        </section>
      </div>
    </section>
  )
}

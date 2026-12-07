import { useState } from 'react'
import { AllRequests } from '../components/hr/AllRequests'
import { BalanceAdmin } from '../components/hr/BalanceAdmin'
import { HolidaysAdmin } from '../components/hr/HolidaysAdmin'
import { UsersAdmin } from '../components/hr/UsersAdmin'

const TABS = {
  requests: ['Tüm talepler', AllRequests],
  users: ['Kullanıcılar', UsersAdmin],
  balances: ['Bakiye düzeltme', BalanceAdmin],
  holidays: ['Resmi tatiller', HolidaysAdmin],
} as const

type Tab = keyof typeof TABS

export function HrPage() {
  const [tab, setTab] = useState<Tab>('requests')
  const Current = TABS[tab][1]
  return (
    <section className="stack">
      <h2>İK İşlemleri</h2>
      <div className="tabs" role="tablist">
        {(Object.keys(TABS) as Tab[]).map((key) => (
          <button key={key} role="tab" aria-selected={tab === key} onClick={() => setTab(key)}>
            {TABS[key][0]}
          </button>
        ))}
      </div>
      <Current />
    </section>
  )
}

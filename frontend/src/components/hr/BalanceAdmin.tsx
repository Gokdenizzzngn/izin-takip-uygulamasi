import { useQuery } from '@tanstack/react-query'
import { type FormEvent, useState } from 'react'
import { api } from '../../api/endpoints'
import { keys, useAdminMutation } from '../../api/queries'
import { formatDate } from '../../lib/format'
import { BalanceCard } from '../BalanceCard'
import { Empty, ErrorText, Loading } from '../common'

function UserBalance({ userId }: { userId: number }) {
  const balance = useQuery({
    queryKey: keys.userBalance(userId),
    queryFn: () => api.userBalance(userId),
  })
  const history = useQuery({
    queryKey: keys.adjustments(userId),
    queryFn: () => api.adjustments(userId),
  })
  const add = useAdminMutation((body: { days: number; note: string }) =>
    api.addAdjustment(userId, body),
  )
  const [days, setDays] = useState('')
  const [note, setNote] = useState('')

  async function onSubmit(e: FormEvent) {
    e.preventDefault()
    await add.mutateAsync({ days: Number(days), note: note.trim() })
    setDays('')
    setNote('')
  }

  return (
    <>
      {balance.isPending && <Loading />}
      <ErrorText error={balance.error} />
      {balance.data && <BalanceCard balance={balance.data} />}
      <div className="split">
        <form className="card form" onSubmit={(e) => void onSubmit(e).catch(() => {})}>
          <h3>Düzeltme ekle</h3>
          <label>
            Gün (+ ekler, − düşer)
            <input
              type="number"
              value={days}
              onChange={(e) => setDays(e.target.value)}
              min={-365}
              max={365}
              required
            />
          </label>
          <label>
            Açıklama (zorunlu)
            <input
              value={note}
              onChange={(e) => setNote(e.target.value)}
              minLength={3}
              placeholder="örn. Önceki sistemden devir"
              required
            />
          </label>
          <ErrorText error={add.error} />
          <button type="submit" disabled={add.isPending || days === '' || Number(days) === 0}>
            Kaydet
          </button>
        </form>
        <section className="card grow">
          <h3>Düzeltme geçmişi</h3>
          {history.data?.length === 0 && <Empty>Düzeltme yok.</Empty>}
          <ul>
            {history.data?.map((a) => (
              <li key={a.id}>
                <strong>
                  {a.days > 0 ? '+' : ''}
                  {a.days} gün
                </strong>{' '}
                — {a.note}{' '}
                <span className="muted">
                  ({formatDate(a.created_at)}, {a.created_by?.full_name})
                </span>
              </li>
            ))}
          </ul>
        </section>
      </div>
    </>
  )
}

export function BalanceAdmin() {
  const users = useQuery({ queryKey: keys.users, queryFn: api.users })
  const [userId, setUserId] = useState<number | null>(null)

  return (
    <section className="stack">
      <label className="card">
        Çalışan seçin
        <select
          value={userId ?? ''}
          onChange={(e) => setUserId(e.target.value ? Number(e.target.value) : null)}
        >
          <option value="">—</option>
          {users.data
            ?.filter((u) => u.is_active)
            .map((u) => (
              <option key={u.id} value={u.id}>
                {u.full_name}
              </option>
            ))}
        </select>
      </label>
      {userId !== null && <UserBalance key={userId} userId={userId} />}
    </section>
  )
}

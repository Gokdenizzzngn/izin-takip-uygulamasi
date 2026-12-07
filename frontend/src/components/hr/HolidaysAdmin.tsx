import { useQuery } from '@tanstack/react-query'
import { type FormEvent, useState } from 'react'
import { api } from '../../api/endpoints'
import { keys, useAdminMutation } from '../../api/queries'
import { formatDate } from '../../lib/format'
import { Empty, ErrorText, Loading } from '../common'

export function HolidaysAdmin() {
  const [year, setYear] = useState(() => new Date().getFullYear())
  const holidays = useQuery({ queryKey: keys.holidays(year), queryFn: () => api.holidays(year) })
  const add = useAdminMutation(api.addHoliday)
  const remove = useAdminMutation(api.deleteHoliday)
  const [date, setDate] = useState('')
  const [name, setName] = useState('')

  async function onSubmit(e: FormEvent) {
    e.preventDefault()
    await add.mutateAsync({ date, name: name.trim() })
    setDate('')
    setName('')
  }

  return (
    <div className="split">
      <section className="card grow">
        <div className="row spread">
          <h3>Resmi tatiller</h3>
          <label className="row">
            Yıl
            <select value={year} onChange={(e) => setYear(Number(e.target.value))}>
              {[year - 1, year, year + 1].map((y) => (
                <option key={y} value={y}>
                  {y}
                </option>
              ))}
            </select>
          </label>
        </div>
        <p className="muted">
          Tatiller iş günü hesabını etkiler. Mevcut taleplerin gün sayısı oluşturuldukları anda
          sabitlenir.
        </p>
        <ErrorText error={holidays.error ?? remove.error} />
        {holidays.isPending && <Loading />}
        {holidays.data?.length === 0 && <Empty>Bu yıl için tatil tanımlı değil.</Empty>}
        {holidays.data && holidays.data.length > 0 && (
          <table>
            <tbody>
              {holidays.data.map((h) => (
                <tr key={h.id}>
                  <td>{formatDate(h.date)}</td>
                  <td>{h.name}</td>
                  <td>
                    <button
                      type="button"
                      className="secondary"
                      disabled={remove.isPending}
                      onClick={() => {
                        if (window.confirm(`${h.name} silinsin mi?`)) remove.mutate(h.id)
                      }}
                    >
                      Sil
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>
      <form className="card form" onSubmit={(e) => void onSubmit(e).catch(() => {})}>
        <h3>Tatil ekle</h3>
        <label>
          Tarih
          <input type="date" value={date} onChange={(e) => setDate(e.target.value)} required />
        </label>
        <label>
          Ad
          <input value={name} onChange={(e) => setName(e.target.value)} required minLength={2} />
        </label>
        <ErrorText error={add.error} />
        <button type="submit" disabled={add.isPending}>
          Ekle
        </button>
      </form>
    </div>
  )
}

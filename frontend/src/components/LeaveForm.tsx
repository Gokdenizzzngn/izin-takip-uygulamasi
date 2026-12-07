import { useQuery } from '@tanstack/react-query'
import { type FormEvent, useState } from 'react'
import { api } from '../api/endpoints'
import { useCreateLeave } from '../api/queries'
import { LEAVE_TYPE_LABELS, type LeaveType } from '../api/types'
import { todayIso } from '../lib/format'
import { ErrorText } from './common'

type Props = { available?: number; onCreated?: () => void }

const REASON_REQUIRED: LeaveType[] = ['EXCUSE', 'UNPAID']

export function LeaveForm({ available, onCreated }: Props) {
  const [leaveType, setLeaveType] = useState<LeaveType>('ANNUAL')
  const [start, setStart] = useState('')
  const [end, setEnd] = useState('')
  const [reason, setReason] = useState('')
  const create = useCreateLeave()

  const rangeValid = Boolean(start && end && end >= start)
  // Working days come from the server (holidays live there); the client never counts them.
  const preview = useQuery({
    queryKey: ['preview', start, end],
    queryFn: () => api.previewLeave(start, end),
    enabled: rangeValid,
    retry: false,
  })
  const days = preview.data?.working_days
  const overBalance =
    leaveType === 'ANNUAL' && days !== undefined && available !== undefined && days > available

  async function onSubmit(e: FormEvent) {
    e.preventDefault()
    await create.mutateAsync({
      leave_type: leaveType,
      start_date: start,
      end_date: end,
      reason: reason.trim() || null,
    })
    setStart('')
    setEnd('')
    setReason('')
    onCreated?.()
  }

  return (
    <form className="card form" onSubmit={(e) => void onSubmit(e).catch(() => {})}>
      <h3>Yeni izin talebi</h3>
      <label>
        İzin türü
        <select value={leaveType} onChange={(e) => setLeaveType(e.target.value as LeaveType)}>
          {Object.entries(LEAVE_TYPE_LABELS).map(([value, label]) => (
            <option key={value} value={value}>
              {label}
            </option>
          ))}
        </select>
      </label>
      <div className="row">
        <label>
          Başlangıç
          <input
            type="date"
            value={start}
            min={todayIso()}
            onChange={(e) => setStart(e.target.value)}
            required
          />
        </label>
        <label>
          Bitiş
          <input
            type="date"
            value={end}
            min={start || todayIso()}
            onChange={(e) => setEnd(e.target.value)}
            required
          />
        </label>
      </div>
      <div className="muted" aria-live="polite">
        {!rangeValid && 'Tarih aralığı seçin.'}
        {rangeValid && preview.isPending && 'İş günü hesaplanıyor…'}
        {rangeValid && preview.isError && <ErrorText error={preview.error} />}
        {rangeValid && days !== undefined && (
          <span>
            <strong data-testid="working-days">{days} iş günü</strong>
            {leaveType === 'ANNUAL' &&
              available !== undefined &&
              ` · kullanılabilir: ${available} gün`}
          </span>
        )}
      </div>
      {overBalance && (
        <p className="warning">Seçilen gün sayısı kullanılabilir bakiyenizi aşıyor.</p>
      )}
      <label>
        Açıklama {REASON_REQUIRED.includes(leaveType) ? '(zorunlu)' : '(isteğe bağlı)'}
        <textarea
          value={reason}
          onChange={(e) => setReason(e.target.value)}
          rows={2}
          maxLength={1000}
          required={REASON_REQUIRED.includes(leaveType)}
        />
      </label>
      <ErrorText error={create.error} />
      {create.isSuccess && <p className="success">İzin talebiniz oluşturuldu.</p>}
      <button type="submit" disabled={create.isPending || days === 0}>
        {create.isPending ? 'Gönderiliyor…' : 'Talep oluştur'}
      </button>
    </form>
  )
}

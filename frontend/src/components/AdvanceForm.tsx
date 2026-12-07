import { type FormEvent, useState } from 'react'
import { useCreateAdvance } from '../api/queries'
import { normalizeAmount } from '../lib/format'
import { ErrorText } from './common'

export function AdvanceForm() {
  const [amount, setAmount] = useState('')
  const [reason, setReason] = useState('')
  const create = useCreateAdvance()

  async function onSubmit(e: FormEvent) {
    e.preventDefault()
    await create.mutateAsync({ amount: normalizeAmount(amount), reason: reason.trim() })
    setAmount('')
    setReason('')
  }

  return (
    <form className="card form" onSubmit={(e) => void onSubmit(e).catch(() => {})}>
      <h3>Yeni avans talebi</h3>
      <label>
        Tutar (TL)
        <input
          inputMode="decimal"
          value={amount}
          onChange={(e) => setAmount(e.target.value)}
          placeholder="örn. 2500,00"
          required
        />
      </label>
      <label>
        Açıklama (zorunlu)
        <textarea
          value={reason}
          onChange={(e) => setReason(e.target.value)}
          rows={2}
          maxLength={1000}
          required
        />
      </label>
      <p className="muted">
        En fazla 100.000,00 TL. Aynı anda tek bir bekleyen avans talebiniz olabilir.
      </p>
      <ErrorText error={create.error} />
      {create.isSuccess && <p className="success">Avans talebiniz oluşturuldu.</p>}
      <button type="submit" disabled={create.isPending}>
        {create.isPending ? 'Gönderiliyor…' : 'Talep oluştur'}
      </button>
    </form>
  )
}

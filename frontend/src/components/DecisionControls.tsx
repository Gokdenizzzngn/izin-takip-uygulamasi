import { useState } from 'react'
import type { RequestKind } from '../api/endpoints'
import { useDecide } from '../api/queries'
import { ErrorText } from './common'

type Props = { kind: RequestKind; id: number }

/** Approve, or reject with a mandatory note (SPEC §4). */
export function DecisionControls({ kind, id }: Props) {
  const decide = useDecide()
  const [rejecting, setRejecting] = useState(false)
  const [note, setNote] = useState('')

  if (rejecting) {
    return (
      <div className="decision">
        <label>
          Red gerekçesi
          <textarea
            value={note}
            onChange={(e) => setNote(e.target.value)}
            rows={2}
            maxLength={1000}
          />
        </label>
        <div className="row">
          <button
            type="button"
            className="danger"
            disabled={!note.trim() || decide.isPending}
            onClick={() => decide.mutate({ kind, id, approve: false, note: note.trim() })}
          >
            Reddet
          </button>
          <button type="button" className="secondary" onClick={() => setRejecting(false)}>
            Vazgeç
          </button>
        </div>
        <ErrorText error={decide.error} />
      </div>
    )
  }

  return (
    <div className="decision">
      <div className="row">
        <button
          type="button"
          disabled={decide.isPending}
          onClick={() => decide.mutate({ kind, id, approve: true, note: null })}
        >
          Onayla
        </button>
        <button type="button" className="secondary" onClick={() => setRejecting(true)}>
          Reddet…
        </button>
      </div>
      <ErrorText error={decide.error} />
    </div>
  )
}

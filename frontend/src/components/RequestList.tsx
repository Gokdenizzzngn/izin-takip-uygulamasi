import { useCancel } from '../api/queries'
import { LEAVE_TYPE_LABELS, type AnyRequest } from '../api/types'
import { formatDate, formatMoney, formatRange } from '../lib/format'
import { DecisionControls } from './DecisionControls'
import { Empty, ErrorText, StatusBadge } from './common'

type Props = {
  requests: AnyRequest[]
  /** Show the requester column (team / HR views). */
  showOwner?: boolean
  emptyText?: string
}

function Subject({ r }: { r: AnyRequest }) {
  if (r.kind === 'leave') {
    return (
      <>
        <strong>{LEAVE_TYPE_LABELS[r.leave_type]}</strong>
        <div>
          {formatRange(r.start_date, r.end_date)} · {r.working_days} iş günü
        </div>
      </>
    )
  }
  return (
    <>
      <strong>Avans</strong>
      <div>{formatMoney(r.amount)}</div>
    </>
  )
}

function History({ r }: { r: AnyRequest }) {
  const lines: string[] = []
  if (r.manager_decided_by) {
    lines.push(
      `Yönetici: ${r.manager_decided_by.full_name}${r.manager_note ? ` — “${r.manager_note}”` : ''}`,
    )
  }
  if (r.hr_decided_by) {
    lines.push(`İK: ${r.hr_decided_by.full_name}${r.hr_note ? ` — “${r.hr_note}”` : ''}`)
  }
  return (
    <ul className="history">
      {lines.map((l) => (
        <li key={l}>{l}</li>
      ))}
    </ul>
  )
}

export function RequestList({ requests, showOwner = false, emptyText = 'Talep yok.' }: Props) {
  const cancel = useCancel()
  if (requests.length === 0) return <Empty>{emptyText}</Empty>

  return (
    <>
      <ErrorText error={cancel.error} />
      <table className="requests">
        <thead>
          <tr>
            {showOwner && <th>Çalışan</th>}
            <th>Talep</th>
            <th>Açıklama</th>
            <th>Durum</th>
            <th>İşlem</th>
          </tr>
        </thead>
        <tbody>
          {requests.map((r) => (
            <tr key={`${r.kind}-${r.id}`} data-testid={`request-${r.kind}-${r.id}`}>
              {showOwner && <td>{r.user.full_name}</td>}
              <td>
                <Subject r={r} />
                <small className="muted">Oluşturma: {formatDate(r.created_at)}</small>
              </td>
              <td>{r.reason ?? <span className="muted">—</span>}</td>
              <td>
                <StatusBadge status={r.status} />
                <History r={r} />
              </td>
              <td>
                {r.actions.can_decide && <DecisionControls kind={r.kind} id={r.id} />}
                {r.actions.can_cancel && (
                  <button
                    type="button"
                    className="secondary"
                    disabled={cancel.isPending}
                    onClick={() => {
                      if (window.confirm('Talep iptal edilsin mi?')) {
                        cancel.mutate({ kind: r.kind, id: r.id })
                      }
                    }}
                  >
                    İptal et
                  </button>
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </>
  )
}

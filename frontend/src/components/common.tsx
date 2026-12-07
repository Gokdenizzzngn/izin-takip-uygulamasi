import { ApiError } from '../api/client'
import { STATUS_LABELS, type RequestStatus } from '../api/types'

export function StatusBadge({ status }: { status: RequestStatus }) {
  return <span className={`badge badge-${status.toLowerCase()}`}>{STATUS_LABELS[status]}</span>
}

export function ErrorText({ error }: { error: unknown }) {
  if (!error) return null
  const message =
    error instanceof ApiError ? error.message : 'Beklenmeyen bir hata oluştu. Tekrar deneyin.'
  return (
    <p role="alert" className="error">
      {message}
    </p>
  )
}

export function Loading() {
  return <p className="muted">Yükleniyor…</p>
}

export function Empty({ children }: { children: string }) {
  return <p className="muted">{children}</p>
}

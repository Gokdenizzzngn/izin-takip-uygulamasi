import { useQuery } from '@tanstack/react-query'
import { apiFetch } from '../api/client'

type Health = { status: string; database: string }

export function HomePage() {
  const health = useQuery({
    queryKey: ['health'],
    queryFn: () => apiFetch<Health>('/health'),
  })

  return (
    <main>
      <h1>İzin Takip</h1>
      <p>
        Sistem durumu: {health.isPending && <span>kontrol ediliyor…</span>}
        {health.isError && <span>bağlantı hatası</span>}
        {health.data && (
          <span>
            backend {health.data.status}, veritabanı {health.data.database}
          </span>
        )}
      </p>
    </main>
  )
}

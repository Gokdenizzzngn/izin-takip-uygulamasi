import type { Balance } from '../api/types'

export function BalanceCard({ balance }: { balance: Balance }) {
  const items: [string, number, string?][] = [
    ['Kullanılabilir', balance.available, 'Yeni talepte kullanabileceğiniz gün'],
    ['Kalan', balance.remaining, 'Hak edilen + düzeltme − kullanılan'],
    ['Onay bekleyen', balance.pending],
    ['Kullanılan', balance.used],
    ['Hak edilen', balance.earned, `${balance.service_years} tamamlanmış hizmet yılı`],
  ]
  if (balance.adjustment !== 0) items.push(['İK düzeltmesi', balance.adjustment])

  return (
    <section className="card" aria-label="İzin bakiyesi">
      <h3>Yıllık izin bakiyesi</h3>
      <dl className="stats">
        {items.map(([label, value, hint]) => (
          <div key={label} title={hint}>
            <dt>{label}</dt>
            <dd>{value} gün</dd>
          </div>
        ))}
      </dl>
    </section>
  )
}

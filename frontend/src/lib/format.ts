const dateFmt = new Intl.DateTimeFormat('tr-TR', {
  day: '2-digit',
  month: 'short',
  year: 'numeric',
})
const moneyFmt = new Intl.NumberFormat('tr-TR', { style: 'currency', currency: 'TRY' })

/** "2026-12-14" -> "14 Ara 2026". Parsed as a local calendar date (no timezone shift). */
export function formatDate(iso: string): string {
  const [y, m, d] = iso.slice(0, 10).split('-').map(Number)
  return dateFmt.format(new Date(y, m - 1, d))
}

export function formatRange(start: string, end: string): string {
  return start === end ? formatDate(start) : `${formatDate(start)} – ${formatDate(end)}`
}

/** API sends decimals as strings ("2500.50"); format without float surprises for display. */
export function formatMoney(amount: string | number): string {
  return moneyFmt.format(Number(amount))
}

/** Today as YYYY-MM-DD in the browser's local time. */
export function todayIso(): string {
  const now = new Date()
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`
}

/** Accepts "2500", "2500,5", "2.500,50", "100.000" or "2500.50"; returns a dot-decimal string. */
export function normalizeAmount(input: string): string {
  const s = input.replace(/\s/g, '')
  // Turkish notation "2.500,50": dots group thousands, the comma is the decimal separator.
  if (s.includes(',')) return s.replace(/\./g, '').replace(',', '.')
  // "100.000" (only three-digit groups after dots) is a thousands-grouped integer, not 100.0.
  if (/^\d{1,3}(\.\d{3})+$/.test(s)) return s.replace(/\./g, '')
  return s
}

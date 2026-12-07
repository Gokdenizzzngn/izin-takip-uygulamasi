import { describe, expect, it } from 'vitest'
import { mergeRequests } from './requests'
import { formatDate, formatMoney, formatRange, normalizeAmount } from './format'
import { advance, leave } from '../test/fixtures'

describe('format helpers', () => {
  it('formats ISO dates as calendar dates without a timezone shift', () => {
    // new Date('2026-01-01') would be UTC midnight and could render as 31 Dec in UTC-x zones.
    expect(formatDate('2026-01-01')).toBe('01 Oca 2026')
  })

  it('shows timestamps as the Istanbul calendar day (SPEC §5.4), not the UTC day', () => {
    expect(formatDate('2026-12-07T23:30:00Z')).toBe('08 Ara 2026') // 02:30 in Istanbul
    expect(formatDate('2026-12-07T20:30:00Z')).toBe('07 Ara 2026') // 23:30 in Istanbul
  })

  it('collapses single-day ranges', () => {
    expect(formatRange('2026-12-14', '2026-12-14')).toBe('14 Ara 2026')
    expect(formatRange('2026-12-14', '2026-12-18')).toBe('14 Ara 2026 – 18 Ara 2026')
  })

  it('formats money in Turkish lira', () => {
    expect(formatMoney('2500.50').replace(/\s/g, ' ')).toBe('₺2.500,50')
  })

  it.each([
    ['2500', '2500'],
    ['2500,5', '2500.5'],
    [' 2 500,75 ', '2500.75'],
    ['2500.50', '2500.50'],
    // Turkish style: dot groups thousands, comma is the decimal separator
    ['2.500,50', '2500.50'],
    ['100.000', '100000'],
    ['1.250.000,5', '1250000.5'],
    // a dot not followed by exactly three-digit groups stays a decimal point
    ['2.5', '2.5'],
    ['2500.5', '2500.5'],
  ])('normalizes amount %j to %j', (input, expected) => {
    expect(normalizeAmount(input)).toBe(expected)
  })
})

describe('mergeRequests', () => {
  it('merges both kinds newest first and tolerates missing lists', () => {
    const merged = mergeRequests(
      [leave({ id: 1, created_at: '2026-12-01T00:00:00Z' })],
      undefined,
      [advance({ id: 2, created_at: '2026-12-05T00:00:00Z' })],
    )
    expect(merged.map((r) => `${r.kind}-${r.id}`)).toEqual(['advance-2', 'leave-1'])
  })
})

import { describe, expect, it } from 'vitest'

import { centsToInput, formatCents, parseCents } from './money'

describe('parseCents', () => {
  it.each([
    ['12', 1200],
    ['12.3', 1230],
    ['12.34', 1234],
    ['.5', 50],
    ['0', 0],
    [' 7.05 ', 705],
    ['0.10', 10],
  ])('reads %j as %d cents', (text, cents) => {
    expect(parseCents(text)).toBe(cents)
  })

  it.each(['', '.', '-1', '12.345', 'abc', '1,000', '1e3', '12.3.4'])('rejects %j', (text) => {
    expect(parseCents(text)).toBeNull()
  })

  it('avoids floating point errors', () => {
    // 0.29 * 100 is 28.999999999999996 in floating point.
    expect(parseCents('0.29')).toBe(29)
  })
})

describe('formatCents', () => {
  it('formats cents as currency', () => {
    expect(formatCents(1234, 'USD')).toContain('12.34')
  })
})

describe('centsToInput', () => {
  it.each([
    [1230, '12.30'],
    [5, '0.05'],
    [0, '0.00'],
  ])('writes %d as %j', (cents, text) => {
    expect(centsToInput(cents)).toBe(text)
  })
})

import { describe, expect, it } from 'vitest'

import { checkReceipt, tipFromPercent, type ReceiptInput } from './reconcile'

const input = (overrides: Partial<ReceiptInput> = {}): ReceiptInput => ({
  itemPrices: ['30', '10'],
  subtotal: '',
  tax: '4',
  tipMode: 'amount',
  tip: '6',
  total: '',
  ...overrides,
})

describe('tipFromPercent', () => {
  it.each([
    [4000, '15', 600],
    [4000, '18.5', 740],
    [1001, '15', 150], // 150.15 rounds down
    [1003, '15', 150], // 150.45 rounds down
    [1010, '15', 152], // 151.5 rounds half up
    [4000, '0', 0],
  ])('%d cents at %s%% is %d', (subtotal, percent, tip) => {
    expect(tipFromPercent(subtotal, percent)).toBe(tip)
  })

  it('rejects an invalid percentage', () => {
    expect(tipFromPercent(4000, 'abc')).toBeNull()
  })
})

describe('checkReceipt', () => {
  it('fills an empty subtotal and total from the parts', () => {
    expect(checkReceipt(input())).toMatchObject({
      itemCents: [3000, 1000],
      subtotal: 4000,
      tax: 400,
      tip: 600,
      total: 5000,
      subtotalDifference: 0,
      totalDifference: 0,
    })
  })

  it('reports a printed subtotal that differs from the items', () => {
    expect(checkReceipt(input({ subtotal: '41' }))?.subtotalDifference).toBe(100)
  })

  it('reports a printed total that differs from the parts', () => {
    expect(checkReceipt(input({ total: '49.50' }))?.totalDifference).toBe(-50)
  })

  it('works out a percentage tip from the subtotal', () => {
    expect(checkReceipt(input({ tipMode: 'percent', tip: '20' }))?.tip).toBe(800)
  })

  it('treats empty tax and tip as zero', () => {
    expect(checkReceipt(input({ tax: '', tip: '' }))?.total).toBe(4000)
  })

  it('returns null when any amount is invalid', () => {
    expect(checkReceipt(input({ itemPrices: ['30', 'x'] }))).toBeNull()
    expect(checkReceipt(input({ tax: '-1' }))).toBeNull()
  })
})

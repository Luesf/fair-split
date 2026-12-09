// The review screen's money rules (ARCHITECTURE.md section 7, rules 7 and 8). The server
// checks the same rule (backend/app/domain/receipt.py), so a bill that passes here saves.

import { parseCents } from '@/lib/money'

export interface ReceiptInput {
  itemPrices: string[]
  /** Printed subtotal. Empty means "use the sum of the items". */
  subtotal: string
  tax: string
  tipMode: 'amount' | 'percent'
  tip: string
  /** Printed total. Empty means "use subtotal + tax + tip". */
  total: string
}

export interface ReceiptCheck {
  itemCents: number[]
  itemsSum: number
  subtotal: number
  tax: number
  tip: number
  total: number
  /** Printed subtotal minus the items' sum. Must be 0 to save. */
  subtotalDifference: number
  /** Printed total minus (subtotal + tax + tip). Must be 0 to save. */
  totalDifference: number
}

/** Tip as a percentage of the subtotal, rounded half up to a whole cent. */
export function tipFromPercent(subtotalCents: number, percentText: string): number | null {
  // "18.5" parses to 1850 hundredths of a percent, so no floating point is involved.
  const hundredthsOfPercent = parseCents(percentText)
  if (hundredthsOfPercent === null) return null
  // Both operands are integers far below 2^53, so this division and floor are exact.
  return Math.floor((subtotalCents * hundredthsOfPercent + 5000) / 10000)
}

/** Returns the numbers and both differences, or null if any amount is not valid. */
export function checkReceipt(input: ReceiptInput): ReceiptCheck | null {
  const itemCents: number[] = []
  for (const text of input.itemPrices) {
    const cents = parseCents(text)
    if (cents === null) return null
    itemCents.push(cents)
  }
  const itemsSum = itemCents.reduce((sum, cents) => sum + cents, 0)

  const subtotal = input.subtotal.trim() === '' ? itemsSum : parseCents(input.subtotal)
  const tax = input.tax.trim() === '' ? 0 : parseCents(input.tax)
  if (subtotal === null || tax === null) return null

  let tip: number | null
  if (input.tip.trim() === '') tip = 0
  else if (input.tipMode === 'percent') tip = tipFromPercent(subtotal, input.tip)
  else tip = parseCents(input.tip)
  if (tip === null) return null

  const expectedTotal = subtotal + tax + tip
  const total = input.total.trim() === '' ? expectedTotal : parseCents(input.total)
  if (total === null) return null

  return {
    itemCents,
    itemsSum,
    subtotal,
    tax,
    tip,
    total,
    subtotalDifference: subtotal - itemsSum,
    totalDifference: total - expectedTotal,
  }
}

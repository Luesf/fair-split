import { useId, useState, type SubmitEvent } from 'react'

import { ErrorMessage } from '@/components/ErrorMessage'
import { centsToInput, formatCents } from '@/lib/money'

import { checkReceipt } from './reconcile'

// Currencies with two decimal places, since amounts are stored in cents.
const CURRENCIES = ['USD', 'EUR', 'GBP', 'CAD', 'MXN', 'AUD']

/** What the form produces: a receipt whose numbers add up. Existing items keep their id. */
export interface ReceiptDraft {
  title: string
  currency: string
  items: { id?: string; name: string; price_cents: number }[]
  subtotal_cents: number
  tax_cents: number
  tip_cents: number
  total_cents: number
}

/**
 * Starting values: a bill being edited, or what the AI read from a photo. A null amount
 * was not found on the receipt and starts empty.
 */
export interface ReceiptStart {
  title?: string
  currency?: string | null
  items: { id?: string; name: string; price_cents: number }[]
  subtotal_cents: number | null
  tax_cents: number | null
  tip_cents: number | null
  total_cents: number | null
}

const amountInput = (cents: number | null | undefined) =>
  cents === null || cents === undefined ? '' : centsToInput(cents)

interface ItemRow {
  key: string
  id?: string
  name: string
  price: string
}

const newRow = (): ItemRow => ({ key: crypto.randomUUID(), name: '', price: '' })

interface ReviewFormProps {
  heading: string
  submitLabel: string
  initial?: ReceiptStart
  pending: boolean
  error: unknown
  onSubmit: (draft: ReceiptDraft) => void
}

/**
 * Enter or correct a receipt. Nothing can be submitted until the numbers add up
 * (ARCHITECTURE.md section 7, rule 7). Saving is up to the page that uses the form.
 */
export function ReviewForm({
  heading,
  submitLabel,
  initial,
  pending,
  error,
  onSubmit,
}: ReviewFormProps) {
  const formId = useId()
  const [title, setTitle] = useState(initial?.title ?? '')
  const [currency, setCurrency] = useState(() =>
    initial?.currency && CURRENCIES.includes(initial.currency) ? initial.currency : 'USD',
  )
  const [rows, setRows] = useState<ItemRow[]>(() =>
    initial && initial.items.length > 0
      ? initial.items.map((item) => ({
          key: crypto.randomUUID(),
          id: item.id,
          name: item.name,
          price: centsToInput(item.price_cents),
        }))
      : [newRow()],
  )
  const [subtotal, setSubtotal] = useState(amountInput(initial?.subtotal_cents))
  const [tax, setTax] = useState(amountInput(initial?.tax_cents))
  const [tipMode, setTipMode] = useState<'amount' | 'percent'>(initial ? 'amount' : 'percent')
  const [tip, setTip] = useState(amountInput(initial?.tip_cents))
  const [total, setTotal] = useState(amountInput(initial?.total_cents))

  const check = checkReceipt({
    itemPrices: rows.map((row) => row.price),
    subtotal,
    tax,
    tipMode,
    tip,
    total,
  })
  const namesValid = rows.every((row) => row.name.trim() !== '')
  const addsUp = check !== null && check.subtotalDifference === 0 && check.totalDifference === 0
  const canSave = title.trim() !== '' && namesValid && addsUp && !pending
  const money = (cents: number) => formatCents(cents, currency)

  function updateRow(key: string, change: Partial<ItemRow>) {
    setRows((current) => current.map((row) => (row.key === key ? { ...row, ...change } : row)))
  }

  function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!canSave) return
    onSubmit({
      title: title.trim(),
      currency,
      items: rows.map((row, i) => ({
        ...(row.id ? { id: row.id } : {}),
        name: row.name.trim(),
        price_cents: check.itemCents[i] ?? 0,
      })),
      subtotal_cents: check.subtotal,
      tax_cents: check.tax,
      tip_cents: check.tip,
      total_cents: check.total,
    })
  }

  return (
    <form onSubmit={handleSubmit} className="card stack" aria-labelledby={`${formId}-heading`}>
      <h2 id={`${formId}-heading`}>{heading}</h2>

      <div className="row">
        <label className="grow">
          Title
          <input
            value={title}
            onChange={(e) => {
              setTitle(e.target.value)
            }}
            maxLength={80}
            placeholder="Friday dinner"
          />
        </label>
        <label>
          Currency
          <select
            value={currency}
            onChange={(e) => {
              setCurrency(e.target.value)
            }}
          >
            {CURRENCIES.map((code) => (
              <option key={code}>{code}</option>
            ))}
          </select>
        </label>
      </div>

      <fieldset className="stack">
        <legend>Items</legend>
        {rows.map((row, index) => (
          <div className="row" key={row.key}>
            <input
              className="grow"
              aria-label={`Item ${String(index + 1)} name`}
              value={row.name}
              onChange={(e) => {
                updateRow(row.key, { name: e.target.value })
              }}
              maxLength={100}
              placeholder="Item"
            />
            <input
              className="amount"
              aria-label={`Item ${String(index + 1)} price`}
              inputMode="decimal"
              value={row.price}
              onChange={(e) => {
                updateRow(row.key, { price: e.target.value })
              }}
              placeholder="0.00"
            />
            <button
              type="button"
              className="secondary"
              aria-label={`Remove item ${String(index + 1)}`}
              disabled={rows.length === 1}
              onClick={() => {
                setRows((current) => current.filter((r) => r.key !== row.key))
              }}
            >
              ✕
            </button>
          </div>
        ))}
        <button
          type="button"
          className="secondary"
          disabled={rows.length >= 200}
          onClick={() => {
            setRows((current) => [...current, newRow()])
          }}
        >
          Add item
        </button>
      </fieldset>

      <div className="row wrap">
        <label>
          Subtotal
          <input
            className="amount"
            inputMode="decimal"
            value={subtotal}
            onChange={(e) => {
              setSubtotal(e.target.value)
            }}
            placeholder={check ? money(check.itemsSum) : ''}
          />
        </label>
        <label>
          Tax
          <input
            className="amount"
            inputMode="decimal"
            value={tax}
            onChange={(e) => {
              setTax(e.target.value)
            }}
            placeholder="0.00"
          />
        </label>
        <label>
          Tip
          <span className="row">
            <input
              className="amount"
              inputMode="decimal"
              value={tip}
              onChange={(e) => {
                setTip(e.target.value)
              }}
              placeholder="0"
            />
            <select
              aria-label="Tip as"
              value={tipMode}
              onChange={(e) => {
                setTipMode(e.target.value === 'amount' ? 'amount' : 'percent')
              }}
            >
              <option value="percent">%</option>
              <option value="amount">{currency}</option>
            </select>
          </span>
        </label>
        <label>
          Total
          <input
            className="amount"
            inputMode="decimal"
            value={total}
            onChange={(e) => {
              setTotal(e.target.value)
            }}
            placeholder={check ? money(check.subtotal + check.tax + check.tip) : ''}
          />
        </label>
      </div>

      <div aria-live="polite" className="stack">
        {check === null && <p className="warning">Enter amounts like 12 or 12.50.</p>}
        {check !== null && check.subtotalDifference !== 0 && (
          <p className="warning">
            The items add up to {money(check.itemsSum)}, but the subtotal is {money(check.subtotal)}{' '}
            ({money(Math.abs(check.subtotalDifference))}{' '}
            {check.subtotalDifference > 0 ? 'missing from the items' : 'too much in the items'}).
          </p>
        )}
        {check !== null && check.totalDifference !== 0 && (
          <p className="warning">
            Subtotal + tax + tip is {money(check.subtotal + check.tax + check.tip)}, but the total
            is {money(check.total)} (a difference of {money(Math.abs(check.totalDifference))}
            ).
          </p>
        )}
        {check !== null && addsUp && check.tip > 0 && tipMode === 'percent' && (
          <p className="muted">Tip: {money(check.tip)}</p>
        )}
      </div>

      {error !== null && error !== undefined && <ErrorMessage error={error} />}

      <button type="submit" disabled={!canSave}>
        {pending ? 'Saving…' : submitLabel}
      </button>
    </form>
  )
}

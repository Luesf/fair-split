import { ErrorMessage } from '@/components/ErrorMessage'
import type { Bill } from '@/lib/api-types'

import { useDeleteBill, useUpdateBill } from './api'

interface OrganizerPanelProps {
  shareToken: string
  adminToken: string
  bill: Bill
  onEditReceipt: () => void
  onDeleted: () => void
}

const NOBODY = ''
const SEVERAL = 'several'

/** Organizer-only controls: who paid, lock, edit the receipt, delete. */
export function OrganizerPanel({
  shareToken,
  adminToken,
  bill,
  onEditReceipt,
  onDeleted,
}: OrganizerPanelProps) {
  const updateBill = useUpdateBill(shareToken, adminToken)
  const deleteBill = useDeleteBill(shareToken, adminToken)
  const busy = updateBill.isPending || deleteBill.isPending
  const locked = bill.status === 'locked'

  // The usual case is one person paying the whole bill. Payments split between several
  // people can be recorded through the API; the select then says so.
  const payers = bill.participants.filter((p) => p.paid_cents > 0)
  const payer =
    payers.length === 0
      ? NOBODY
      : payers.length === 1 && payers[0]?.paid_cents === bill.total_cents
        ? payers[0].id
        : SEVERAL

  function setPayer(participantId: string) {
    updateBill.mutate({
      version: bill.version,
      payments:
        participantId === NOBODY
          ? []
          : [{ participant_id: participantId, paid_cents: bill.total_cents }],
    })
  }

  function remove() {
    if (!window.confirm(`Delete "${bill.title}" for everyone? This cannot be undone.`)) return
    deleteBill.mutate(undefined, { onSuccess: onDeleted })
  }

  return (
    <section className="card stack">
      <h2>Organizer</h2>
      {bill.participants.length > 0 && (
        <label>
          Paid by
          <select
            value={payer}
            disabled={busy}
            onChange={(e) => {
              setPayer(e.target.value)
            }}
          >
            <option value={NOBODY}>Nobody yet</option>
            {payer === SEVERAL && <option value={SEVERAL}>Several people</option>}
            {bill.participants.map((p) => (
              <option key={p.id} value={p.id}>
                {p.display_name}
              </option>
            ))}
          </select>
        </label>
      )}
      <div className="row wrap">
        <button type="button" className="secondary" disabled={busy} onClick={onEditReceipt}>
          Edit receipt
        </button>
        <button
          type="button"
          className="secondary"
          disabled={busy}
          onClick={() => {
            updateBill.mutate({ version: bill.version, status: locked ? 'open' : 'locked' })
          }}
        >
          {locked ? 'Unlock claims' : 'Lock claims'}
        </button>
        <button type="button" className="danger" disabled={busy} onClick={remove}>
          Delete bill
        </button>
      </div>
      {updateBill.isError && <ErrorMessage error={updateBill.error} />}
      {deleteBill.isError && <ErrorMessage error={deleteBill.error} />}
    </section>
  )
}

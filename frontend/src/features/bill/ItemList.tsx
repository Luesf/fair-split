import type { Bill } from '@/lib/api-types'
import { formatCents } from '@/lib/money'

interface ItemListProps {
  bill: Bill
  /** The person whose claims the checkboxes show and change, if any. */
  actingAs: string | null
  disabled: boolean
  onToggle: (itemId: string, claimed: boolean) => void
}

export function ItemList({ bill, actingAs, disabled, onToggle }: ItemListProps) {
  const names = new Map(bill.participants.map((p) => [p.id, p.display_name]))

  return (
    <ul className="items">
      {bill.items.map((item) => {
        const claimers = bill.claims.filter((c) => c.item_id === item.id)
        const mine = actingAs !== null && claimers.some((c) => c.participant_id === actingAs)
        return (
          <li key={item.id} className={mine ? 'item mine' : 'item'}>
            <label className="row">
              {actingAs !== null && (
                <input
                  type="checkbox"
                  checked={mine}
                  disabled={disabled}
                  onChange={(e) => {
                    onToggle(item.id, e.target.checked)
                  }}
                />
              )}
              <span className="grow">{item.name}</span>
              <span>{formatCents(item.price_cents, bill.currency)}</span>
            </label>
            <p className="muted small">
              {claimers.length === 0
                ? 'Unclaimed'
                : claimers.map((c) => names.get(c.participant_id) ?? '?').join(', ')}
            </p>
          </li>
        )
      })}
    </ul>
  )
}

import { ErrorMessage } from '@/components/ErrorMessage'
import { formatCents } from '@/lib/money'

import { useSplit } from './api'

interface SplitViewProps {
  shareToken: string
}

/** Per-person totals, the unclaimed amount, and who pays whom (ARCHITECTURE.md section 8). */
export function SplitView({ shareToken }: SplitViewProps) {
  const split = useSplit(shareToken)

  if (split.isPending) return <p className="muted">Working out the split…</p>
  if (split.isError) return <ErrorMessage error={split.error} />

  const data = split.data
  const money = (cents: number) => formatCents(cents, data.currency)
  const names = new Map(data.people.map((p) => [p.participant_id, p.display_name]))

  return (
    <section className="card stack">
      <h2>Split</h2>
      {data.people.length === 0 ? (
        <p className="muted">Add people to see the split.</p>
      ) : (
        <table>
          <thead>
            <tr>
              <th scope="col">Person</th>
              <th scope="col">Items</th>
              <th scope="col">Tax + tip</th>
              <th scope="col">Total</th>
            </tr>
          </thead>
          <tbody>
            {data.people.map((person) => (
              <tr key={person.participant_id}>
                <th scope="row">{person.display_name}</th>
                <td>{money(person.items_cents)}</td>
                <td>{money(person.tax_cents + person.tip_cents)}</td>
                <td>{money(person.total_cents)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}

      {!data.is_fully_claimed && (
        <p className="warning">
          Unclaimed: {money(data.unclaimed.total_cents)} (including its tax and tip).
        </p>
      )}

      {data.settle_up_ready ? (
        <div className="stack">
          <h3>Settle up</h3>
          {data.transfers.length === 0 ? (
            <p>Everyone is even.</p>
          ) : (
            <ul>
              {data.transfers.map((t) => (
                <li key={`${t.from_participant_id}-${t.to_participant_id}`}>
                  {names.get(t.from_participant_id)} pays {names.get(t.to_participant_id)}{' '}
                  <strong>{money(t.amount_cents)}</strong>
                </li>
              ))}
            </ul>
          )}
        </div>
      ) : (
        data.is_fully_claimed && (
          <p className="muted">Settle-up appears once the organizer records who paid.</p>
        )
      )}
    </section>
  )
}

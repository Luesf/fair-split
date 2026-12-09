import { useState } from 'react'

import { ErrorMessage } from '@/components/ErrorMessage'
import { ApiError } from '@/lib/api-client'
import { formatCents } from '@/lib/money'
import { forgetParticipant, loadAdminToken, loadParticipant } from '@/lib/tokens'

import { AddPersonForm } from './AddPersonForm'
import { useBill, useSetClaim } from './api'
import { ItemList } from './ItemList'
import { ManagePeople } from './ManagePeople'
import { OrganizerPanel } from './OrganizerPanel'
import { PickName } from './PickName'
import { ShareLink } from './ShareLink'

interface BillViewProps {
  shareToken: string
  onEditReceipt: () => void
  onDeleted: () => void
}

export function BillView({ shareToken, onEditReceipt, onDeleted }: BillViewProps) {
  const bill = useBill(shareToken)
  const setClaim = useSetClaim(shareToken)
  const [adminToken] = useState(() => loadAdminToken(shareToken))
  const [identity, setIdentity] = useState(() => loadParticipant(shareToken))
  const [actingAsChoice, setActingAsChoice] = useState<string | null>(null)

  if (bill.isPending) return <p className="muted">Loading the bill…</p>
  if (bill.isError) return <ErrorMessage error={bill.error} />

  const data = bill.data
  const isAdmin = adminToken !== null
  // A stored identity only counts while that name is still picked (the organizer may
  // have released or removed it).
  const me = data.participants.find((p) => p.id === identity?.participantId && p.is_picked)
  const myIdentity = me && identity ? identity : null

  // The organizer can claim for anyone; everyone else only for themselves.
  const actingAs = isAdmin
    ? (data.participants.find((p) => p.id === actingAsChoice)?.id ??
      myIdentity?.participantId ??
      data.participants[0]?.id ??
      null)
    : (myIdentity?.participantId ?? null)
  const claimToken = isAdmin ? adminToken : (myIdentity?.token ?? null)

  function toggle(itemId: string, claimed: boolean) {
    if (actingAs === null || claimToken === null) return
    setClaim.mutate(
      { itemId, participantId: actingAs, claimed, token: claimToken },
      {
        onError: (error) => {
          // Our token no longer works (name released): ask who they are again.
          if (!isAdmin && error instanceof ApiError && error.status === 401) {
            forgetParticipant(shareToken)
            setIdentity(null)
          }
        },
      },
    )
  }

  return (
    <div className="stack">
      <section className="card stack">
        <h2>{data.title}</h2>
        <p>
          Total {formatCents(data.total_cents, data.currency)}
          {data.status === 'locked' && <span className="badge">Locked</span>}
        </p>
        <ShareLink url={`${window.location.origin}/b/${shareToken}`} />
      </section>

      <section className="card stack">
        <h2>People</h2>
        {isAdmin && (
          <>
            <ManagePeople
              shareToken={shareToken}
              adminToken={adminToken}
              participants={data.participants}
            />
            <AddPersonForm shareToken={shareToken} adminToken={adminToken} />
          </>
        )}
        {myIdentity && me ? (
          <p>
            You are <strong>{me.display_name}</strong>.
          </p>
        ) : (
          <PickName
            shareToken={shareToken}
            participants={data.participants}
            onPicked={setIdentity}
          />
        )}
        {isAdmin && data.participants.length > 0 && (
          <label>
            Claiming for
            <select
              value={actingAs ?? ''}
              onChange={(e) => {
                setActingAsChoice(e.target.value)
              }}
            >
              {data.participants.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.display_name}
                </option>
              ))}
            </select>
          </label>
        )}
      </section>

      <section className="card stack">
        <h2>Items</h2>
        {actingAs === null && <p className="muted">Pick your name to claim what you had.</p>}
        <ItemList
          bill={data}
          actingAs={actingAs}
          disabled={setClaim.isPending || data.status === 'locked'}
          onToggle={toggle}
        />
        {setClaim.isError && <ErrorMessage error={setClaim.error} />}
      </section>

      {isAdmin && (
        <OrganizerPanel
          shareToken={shareToken}
          adminToken={adminToken}
          bill={data}
          onEditReceipt={onEditReceipt}
          onDeleted={onDeleted}
        />
      )}
    </div>
  )
}

import { ErrorMessage } from '@/components/ErrorMessage'
import type { Participant } from '@/lib/api-types'

import { useReleaseParticipant, useRemoveParticipant } from './api'

interface ManagePeopleProps {
  shareToken: string
  adminToken: string
  participants: Participant[]
}

/** The organizer can free a name picked by the wrong person, or take someone off the bill. */
export function ManagePeople({ shareToken, adminToken, participants }: ManagePeopleProps) {
  const release = useReleaseParticipant(shareToken, adminToken)
  const remove = useRemoveParticipant(shareToken, adminToken)
  const busy = release.isPending || remove.isPending

  if (participants.length === 0) return null

  return (
    <div className="stack">
      <ul className="items">
        {participants.map((p) => (
          <li key={p.id} className="row">
            <span className="grow">
              {p.display_name} {p.is_picked && <span className="badge">picked</span>}
            </span>
            {p.is_picked && (
              <button
                type="button"
                className="secondary"
                disabled={busy}
                aria-label={`Release ${p.display_name}`}
                onClick={() => {
                  release.mutate(p.id)
                }}
              >
                Release
              </button>
            )}
            <button
              type="button"
              className="secondary"
              disabled={busy}
              aria-label={`Remove ${p.display_name}`}
              onClick={() => {
                if (window.confirm(`Remove ${p.display_name} and their claims?`)) {
                  remove.mutate(p.id)
                }
              }}
            >
              Remove
            </button>
          </li>
        ))}
      </ul>
      {release.isError && <ErrorMessage error={release.error} />}
      {remove.isError && <ErrorMessage error={remove.error} />}
    </div>
  )
}

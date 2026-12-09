import { ErrorMessage } from '@/components/ErrorMessage'
import type { Participant } from '@/lib/api-types'
import { saveParticipant, type ParticipantIdentity } from '@/lib/tokens'

import { useSelectParticipant } from './api'

interface PickNameProps {
  shareToken: string
  participants: Participant[]
  onPicked: (identity: ParticipantIdentity) => void
}

/** "Who are you?": one tap on a free name from the organizer's list. */
export function PickName({ shareToken, participants, onPicked }: PickNameProps) {
  const selectParticipant = useSelectParticipant(shareToken)

  if (participants.length === 0) {
    return <p className="muted">The organizer has not added anyone yet.</p>
  }

  return (
    <div className="stack">
      <p>Who are you?</p>
      <div className="row wrap">
        {participants.map((person) => (
          <button
            key={person.id}
            type="button"
            className="secondary"
            disabled={person.is_picked || selectParticipant.isPending}
            title={person.is_picked ? 'Already picked' : undefined}
            onClick={() => {
              selectParticipant.mutate(person.id, {
                onSuccess: (selected) => {
                  const identity = {
                    participantId: selected.participant.id,
                    token: selected.participant_token,
                  }
                  saveParticipant(shareToken, identity)
                  onPicked(identity)
                },
              })
            }}
          >
            I&apos;m {person.display_name}
          </button>
        ))}
      </div>
      {selectParticipant.isError && <ErrorMessage error={selectParticipant.error} />}
    </div>
  )
}

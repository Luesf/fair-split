import { useState, type SubmitEvent } from 'react'

import { ErrorMessage } from '@/components/ErrorMessage'

import { useAddParticipant } from './api'

interface AddPersonFormProps {
  shareToken: string
  adminToken: string
}

export function AddPersonForm({ shareToken, adminToken }: AddPersonFormProps) {
  const [name, setName] = useState('')
  const addParticipant = useAddParticipant(shareToken, adminToken)

  function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    const trimmed = name.trim()
    if (!trimmed) return
    addParticipant.mutate(trimmed, {
      onSuccess: () => {
        setName('')
      },
    })
  }

  return (
    <form onSubmit={handleSubmit} className="stack">
      <div className="row">
        <input
          className="grow"
          aria-label="Name"
          value={name}
          onChange={(e) => {
            setName(e.target.value)
          }}
          maxLength={40}
          placeholder="Add someone, e.g. Ana"
        />
        <button type="submit" disabled={!name.trim() || addParticipant.isPending}>
          Add
        </button>
      </div>
      {addParticipant.isError && <ErrorMessage error={addParticipant.error} />}
    </form>
  )
}

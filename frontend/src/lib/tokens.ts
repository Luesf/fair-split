// Tokens live in this browser's localStorage, one set per bill (ARCHITECTURE.md section 9).
// They are never put in URLs other than the share link, and never logged.

const adminKey = (shareToken: string) => `fair-split:${shareToken}:admin`
const participantKey = (shareToken: string) => `fair-split:${shareToken}:participant`

export interface ParticipantIdentity {
  participantId: string
  token: string
}

export function saveAdminToken(shareToken: string, token: string): void {
  localStorage.setItem(adminKey(shareToken), token)
}

export function loadAdminToken(shareToken: string): string | null {
  return localStorage.getItem(adminKey(shareToken))
}

export function saveParticipant(shareToken: string, identity: ParticipantIdentity): void {
  localStorage.setItem(participantKey(shareToken), JSON.stringify(identity))
}

export function loadParticipant(shareToken: string): ParticipantIdentity | null {
  const raw = localStorage.getItem(participantKey(shareToken))
  if (!raw) return null
  try {
    const value = JSON.parse(raw) as Partial<ParticipantIdentity>
    if (typeof value.participantId === 'string' && typeof value.token === 'string') {
      return { participantId: value.participantId, token: value.token }
    }
  } catch {
    // Corrupt entry: treat as not picked.
  }
  return null
}

export function forgetParticipant(shareToken: string): void {
  localStorage.removeItem(participantKey(shareToken))
}

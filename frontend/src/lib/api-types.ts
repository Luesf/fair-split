// Shapes of the backend's JSON (backend/app/schemas). Amounts are integer cents.

export type BillStatus = 'open' | 'locked'

export interface ItemIn {
  name: string
  price_cents: number
}

export interface BillCreate {
  title: string
  currency: string
  items: ItemIn[]
  subtotal_cents: number
  tax_cents: number
  tip_cents: number
  total_cents: number
}

export interface Item {
  id: string
  name: string
  price_cents: number
  position: number
}

export interface Participant {
  id: string
  display_name: string
  position: number
  is_picked: boolean
  paid_cents: number
}

export interface Claim {
  item_id: string
  participant_id: string
}

export interface Bill {
  title: string
  currency: string
  subtotal_cents: number
  tax_cents: number
  tip_cents: number
  total_cents: number
  status: BillStatus
  version: number
  created_at: string
  expires_at: string
  items: Item[]
  participants: Participant[]
  claims: Claim[]
}

export interface BillCreated {
  share_token: string
  admin_token: string
  bill: Bill
}

export interface ParticipantSelected {
  participant_token: string
  participant: Participant
}

export interface Amounts {
  items_cents: number
  tax_cents: number
  tip_cents: number
  total_cents: number
}

export interface PersonSplit extends Amounts {
  participant_id: string
  display_name: string
  paid_cents: number
}

export interface Transfer {
  from_participant_id: string
  to_participant_id: string
  amount_cents: number
}

export interface Split {
  version: number
  currency: string
  people: PersonSplit[]
  unclaimed: Amounts
  is_fully_claimed: boolean
  settle_up_ready: boolean
  transfers: Transfer[]
}

// RFC 9457 Problem Details, as every backend error is returned.
export interface Problem {
  type: string
  title: string
  status: number
  detail: string
  request_id: string
  errors?: { location: string[]; message: string }[]
}

/** A receipt read from a photo. Nothing is saved; null means "not found on the receipt". */
export interface Extraction {
  currency: string | null
  items: ItemIn[]
  subtotal_cents: number | null
  tax_cents: number | null
  tip_cents: number | null
  total_cents: number | null
}

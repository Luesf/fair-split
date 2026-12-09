import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { apiRequest } from '@/lib/api-client'
import type { Bill, Participant, ParticipantSelected } from '@/lib/api-types'
import { POLL_INTERVAL_MS, queryKeys } from '@/lib/query-keys'

export function useBill(shareToken: string) {
  return useQuery({
    queryKey: queryKeys.bill(shareToken),
    queryFn: () => apiRequest<Bill>(`/bills/${encodeURIComponent(shareToken)}`),
    refetchInterval: POLL_INTERVAL_MS,
  })
}

/** After any change, refetch everything about this bill (the bill and its split). */
function useRefreshBill(shareToken: string) {
  const queryClient = useQueryClient()
  return () => queryClient.invalidateQueries({ queryKey: queryKeys.bill(shareToken) })
}

export function useAddParticipant(shareToken: string, adminToken: string | null) {
  const refresh = useRefreshBill(shareToken)
  return useMutation({
    mutationFn: (displayName: string) =>
      apiRequest<Participant>(`/bills/${encodeURIComponent(shareToken)}/participants`, {
        method: 'POST',
        body: { display_name: displayName },
        token: adminToken,
      }),
    onSuccess: refresh,
  })
}

export function useSelectParticipant(shareToken: string) {
  const refresh = useRefreshBill(shareToken)
  return useMutation({
    mutationFn: (participantId: string) =>
      apiRequest<ParticipantSelected>(
        `/bills/${encodeURIComponent(shareToken)}/participants/${participantId}/select`,
        { method: 'POST' },
      ),
    onSuccess: refresh,
  })
}

interface ClaimVariables {
  itemId: string
  participantId: string
  claimed: boolean
  token: string
}

export function useSetClaim(shareToken: string) {
  const refresh = useRefreshBill(shareToken)
  return useMutation({
    mutationFn: ({ itemId, participantId, claimed, token }: ClaimVariables) =>
      apiRequest<undefined>(
        `/bills/${encodeURIComponent(shareToken)}/items/${itemId}/claims/${participantId}`,
        { method: claimed ? 'PUT' : 'DELETE', token },
      ),
    onSettled: refresh,
  })
}

export interface BillPatch {
  version: number
  title?: string
  currency?: string
  items?: { id?: string; name: string; price_cents: number }[]
  subtotal_cents?: number
  tax_cents?: number
  tip_cents?: number
  total_cents?: number
  payments?: { participant_id: string; paid_cents: number }[]
  status?: 'open' | 'locked'
}

/** Organizer edits. `version` must be the one the edit is based on (409 if stale). */
export function useUpdateBill(shareToken: string, adminToken: string | null) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (patch: BillPatch) =>
      apiRequest<Bill>(`/bills/${encodeURIComponent(shareToken)}`, {
        method: 'PATCH',
        body: patch,
        token: adminToken,
      }),
    // On success or a version conflict alike, show the latest state.
    onSettled: () => queryClient.invalidateQueries({ queryKey: queryKeys.bill(shareToken) }),
  })
}

export function useDeleteBill(shareToken: string, adminToken: string | null) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: () =>
      apiRequest<undefined>(`/bills/${encodeURIComponent(shareToken)}`, {
        method: 'DELETE',
        token: adminToken,
      }),
    onSuccess: () => {
      queryClient.removeQueries({ queryKey: queryKeys.bill(shareToken) })
    },
  })
}

export function useReleaseParticipant(shareToken: string, adminToken: string | null) {
  const refresh = useRefreshBill(shareToken)
  return useMutation({
    mutationFn: (participantId: string) =>
      apiRequest<Participant>(
        `/bills/${encodeURIComponent(shareToken)}/participants/${participantId}`,
        { method: 'PATCH', body: { release: true }, token: adminToken },
      ),
    onSuccess: refresh,
  })
}

export function useRemoveParticipant(shareToken: string, adminToken: string | null) {
  const refresh = useRefreshBill(shareToken)
  return useMutation({
    mutationFn: (participantId: string) =>
      apiRequest<undefined>(
        `/bills/${encodeURIComponent(shareToken)}/participants/${participantId}`,
        { method: 'DELETE', token: adminToken },
      ),
    onSuccess: refresh,
  })
}

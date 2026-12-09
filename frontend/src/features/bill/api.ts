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

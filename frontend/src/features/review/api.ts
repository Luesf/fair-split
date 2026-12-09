import { useMutation } from '@tanstack/react-query'

import { apiRequest } from '@/lib/api-client'
import type { BillCreate, BillCreated } from '@/lib/api-types'

interface CreateBillVariables {
  bill: BillCreate
  /** Reused on a retry, so a lost response never creates a second bill. */
  idempotencyKey: string
}

export function useCreateBill() {
  return useMutation({
    mutationFn: ({ bill, idempotencyKey }: CreateBillVariables) =>
      apiRequest<BillCreated>('/bills', {
        method: 'POST',
        body: bill,
        headers: { 'Idempotency-Key': idempotencyKey },
      }),
  })
}

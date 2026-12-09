import { useMutation } from '@tanstack/react-query'
import { useRef } from 'react'

import { apiRequest } from '@/lib/api-client'
import type { BillCreate, BillCreated, Extraction } from '@/lib/api-types'
import { resizeForUpload } from '@/lib/image'
import { saveAdminToken } from '@/lib/tokens'

/**
 * Create a bill. The same body is always sent with the same Idempotency-Key, so a retry
 * after a lost response returns the first bill instead of creating a second one.
 */
export function useCreateBill() {
  const lastAttempt = useRef<{ body: string; key: string } | null>(null)
  return useMutation({
    mutationFn: (bill: BillCreate) => {
      const body = JSON.stringify(bill)
      if (lastAttempt.current?.body !== body) {
        lastAttempt.current = { body, key: crypto.randomUUID() }
      }
      return apiRequest<BillCreated>('/bills', {
        method: 'POST',
        body: bill,
        headers: { 'Idempotency-Key': lastAttempt.current.key },
      })
    },
    onSuccess: (created) => {
      saveAdminToken(created.share_token, created.admin_token)
    },
  })
}

/** Read a receipt photo. The photo is shrunk to a JPEG first; nothing is saved. */
export function useExtractReceipt() {
  return useMutation({
    mutationFn: async (photo: Blob) =>
      apiRequest<Extraction>('/extractions', {
        method: 'POST',
        body: await resizeForUpload(photo),
      }),
  })
}

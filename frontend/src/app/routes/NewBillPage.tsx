import { useState } from 'react'
import { useNavigate } from 'react-router'

import { ReviewForm, ScanReceipt, useCreateBill, type ReceiptStart } from '@/features/review'

export function NewBillPage() {
  const navigate = useNavigate()
  const createBill = useCreateBill()
  // What the last photo read, plus a counter so a new photo refills the form.
  const [scanned, setScanned] = useState<{ count: number; receipt: ReceiptStart } | null>(null)

  return (
    <div className="stack">
      <ScanReceipt
        onRead={(receipt) => {
          setScanned((current) => ({ count: (current?.count ?? 0) + 1, receipt }))
        }}
      />
      <ReviewForm
        key={scanned?.count ?? 0}
        heading={scanned ? 'Check the receipt' : 'New bill'}
        submitLabel="Save and get the link"
        initial={scanned?.receipt}
        pending={createBill.isPending}
        error={createBill.error}
        onSubmit={(bill) => {
          createBill.mutate(bill, {
            onSuccess: (created) => {
              void navigate(`/b/${created.share_token}`)
            },
          })
        }}
      />
    </div>
  )
}

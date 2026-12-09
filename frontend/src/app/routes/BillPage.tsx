import { useState } from 'react'
import { useNavigate, useParams } from 'react-router'

import { BillView, useBill, useUpdateBill } from '@/features/bill'
import { ReviewForm } from '@/features/review'
import { SplitView } from '@/features/settle'
import type { Bill } from '@/lib/api-types'
import { loadAdminToken } from '@/lib/tokens'

export function BillPage() {
  const { shareToken = '' } = useParams()
  const navigate = useNavigate()
  // The bill as it was when the organizer started editing; null when not editing.
  const [editing, setEditing] = useState<Bill | null>(null)
  const bill = useBill(shareToken)

  return (
    <>
      {/* Bill pages hold people's names, so search engines must not index them. */}
      <meta name="robots" content="noindex" />
      {editing ? (
        <EditReceipt
          shareToken={shareToken}
          bill={editing}
          onDone={() => {
            setEditing(null)
          }}
        />
      ) : (
        <>
          <BillView
            shareToken={shareToken}
            onEditReceipt={() => {
              if (bill.data) setEditing(bill.data)
            }}
            onDeleted={() => {
              void navigate('/')
            }}
          />
          <SplitView shareToken={shareToken} />
        </>
      )}
    </>
  )
}

interface EditReceiptProps {
  shareToken: string
  bill: Bill
  onDone: () => void
}

/** The review form, filled with the bill. Saving sends the version it started from. */
function EditReceipt({ shareToken, bill, onDone }: EditReceiptProps) {
  const updateBill = useUpdateBill(shareToken, loadAdminToken(shareToken))
  return (
    <div className="stack">
      <ReviewForm
        heading="Edit receipt"
        submitLabel="Save changes"
        initial={bill}
        pending={updateBill.isPending}
        error={updateBill.error}
        onSubmit={(draft) => {
          updateBill.mutate({ version: bill.version, ...draft }, { onSuccess: onDone })
        }}
      />
      <button type="button" className="secondary" onClick={onDone}>
        Cancel
      </button>
    </div>
  )
}

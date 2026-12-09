import { ErrorMessage } from '@/components/ErrorMessage'
import type { Extraction } from '@/lib/api-types'

import { useExtractReceipt } from './api'

interface ScanReceiptProps {
  onRead: (extraction: Extraction) => void
}

/** Take or pick a receipt photo. What the AI reads goes to the review form, never saved. */
export function ScanReceipt({ onRead }: ScanReceiptProps) {
  const extract = useExtractReceipt()

  return (
    <section className="card stack">
      <h2>Scan a receipt</h2>
      <label>
        Receipt photo
        <input
          type="file"
          accept="image/*"
          capture="environment"
          disabled={extract.isPending}
          onChange={(e) => {
            const photo = e.target.files?.[0]
            e.target.value = '' // so choosing the same photo again still triggers a read
            if (photo) extract.mutate(photo, { onSuccess: onRead })
          }}
        />
      </label>
      {extract.isPending && <p className="muted">Reading the receipt…</p>}
      {extract.isError && (
        <>
          <ErrorMessage error={extract.error} />
          <p className="muted">You can type the receipt in below instead.</p>
        </>
      )}
      <p className="muted">
        The photo is only used to read the receipt and is not stored. You check every line before
        saving.
      </p>
    </section>
  )
}

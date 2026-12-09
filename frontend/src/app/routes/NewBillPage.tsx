import { useNavigate } from 'react-router'

import { ReviewForm, useCreateBill } from '@/features/review'

export function NewBillPage() {
  const navigate = useNavigate()
  const createBill = useCreateBill()
  return (
    <ReviewForm
      heading="New bill"
      submitLabel="Save and get the link"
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
  )
}

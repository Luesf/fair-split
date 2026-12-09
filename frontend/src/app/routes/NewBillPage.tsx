import { useNavigate } from 'react-router'

import { ReviewForm } from '@/features/review'

export function NewBillPage() {
  const navigate = useNavigate()
  return (
    <ReviewForm
      onCreated={(created) => {
        void navigate(`/b/${created.share_token}`)
      }}
    />
  )
}

import { useParams } from 'react-router'

import { BillView } from '@/features/bill'
import { SplitView } from '@/features/settle'

export function BillPage() {
  const { shareToken = '' } = useParams()
  return (
    <>
      {/* Bill pages hold people's names, so search engines must not index them. */}
      <meta name="robots" content="noindex" />
      <BillView shareToken={shareToken} />
      <SplitView shareToken={shareToken} />
    </>
  )
}

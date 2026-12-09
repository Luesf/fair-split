import { useQuery } from '@tanstack/react-query'

import { apiRequest } from '@/lib/api-client'
import type { Split } from '@/lib/api-types'
import { queryKeys } from '@/lib/query-keys'

export function useSplit(shareToken: string) {
  return useQuery({
    queryKey: queryKeys.split(shareToken),
    queryFn: () => apiRequest<Split>(`/bills/${encodeURIComponent(shareToken)}/split`),
  })
}

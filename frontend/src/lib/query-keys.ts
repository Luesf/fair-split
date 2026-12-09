// TanStack Query keys, shared so one feature's change can refresh another's data
// without the features importing each other. Everything about a bill sits under
// ['bills', shareToken], so invalidating that prefix refreshes the bill and its split.

export const queryKeys = {
  bill: (shareToken: string) => ['bills', shareToken] as const,
  split: (shareToken: string) => ['bills', shareToken, 'split'] as const,
}

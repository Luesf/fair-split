// TanStack Query keys, shared so one feature's change can refresh another's data
// without the features importing each other. Everything about a bill sits under
// ['bills', shareToken], so invalidating that prefix refreshes the bill and its split.

// How often an open bill page asks for changes (ADR 0005). Each poll sends the last ETag
// through the browser's HTTP cache, so an unchanged bill costs a 304 with no body.
// TanStack Query pauses polling while the tab is in the background.
export const POLL_INTERVAL_MS = 4000

export const queryKeys = {
  bill: (shareToken: string) => ['bills', shareToken] as const,
  split: (shareToken: string) => ['bills', shareToken, 'split'] as const,
}

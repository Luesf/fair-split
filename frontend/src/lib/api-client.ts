import type { Problem } from './api-types'

// Empty in development (Vite forwards /api to the backend). Set at build time for production.
const API_BASE_URL: string = (import.meta.env.VITE_API_BASE_URL as string | undefined) ?? ''

export class ApiError extends Error {
  readonly status: number
  readonly requestId: string | null

  constructor(status: number, detail: string, requestId: string | null) {
    super(detail)
    this.name = 'ApiError'
    this.status = status
    this.requestId = requestId
  }
}

interface RequestOptions {
  method?: 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE'
  body?: unknown
  token?: string | null
  headers?: Record<string, string>
}

/**
 * The only place the app calls fetch (ARCHITECTURE.md section 6).
 * Returns the parsed JSON body, or undefined for 204 No Content.
 * Throws ApiError with the server's Problem Details message on any error status.
 */
export async function apiRequest<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const headers: Record<string, string> = { Accept: 'application/json', ...options.headers }
  // A Blob (such as a photo) is sent as-is with its own type; anything else as JSON.
  const isBlob = options.body instanceof Blob
  if (options.body !== undefined) {
    headers['Content-Type'] = isBlob ? (options.body as Blob).type : 'application/json'
  }
  if (options.token) headers.Authorization = `Bearer ${options.token}`

  let response: Response
  try {
    response = await fetch(`${API_BASE_URL}/api/v1${path}`, {
      method: options.method ?? 'GET',
      headers,
      body:
        options.body === undefined
          ? undefined
          : isBlob
            ? (options.body as Blob)
            : JSON.stringify(options.body),
    })
  } catch {
    throw new ApiError(0, 'Could not reach the server. Check your connection and try again.', null)
  }

  if (!response.ok) {
    const requestId = response.headers.get('X-Request-ID')
    const problem = (await response.json().catch(() => null)) as Partial<Problem> | null
    throw new ApiError(
      response.status,
      problem?.detail ?? `The server answered ${String(response.status)}.`,
      problem?.request_id ?? requestId,
    )
  }
  if (response.status === 204) return undefined as T
  return (await response.json()) as T
}

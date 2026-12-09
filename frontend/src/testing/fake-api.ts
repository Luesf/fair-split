import { vi } from 'vitest'

export interface FakeRequest {
  method: string
  path: string
  body: unknown
  headers: Record<string, string>
}

export interface FakeResponse {
  status?: number
  body?: unknown
  headers?: Record<string, string>
}

/**
 * Replace fetch with a fake backend. `handle` receives each request (path without the
 * /api/v1 prefix) and returns the response. Returns the list of requests made, to assert on.
 */
export function fakeApi(handle: (request: FakeRequest) => FakeResponse): FakeRequest[] {
  const requests: FakeRequest[] = []
  vi.stubGlobal(
    'fetch',
    vi.fn((url: string, init: RequestInit = {}) => {
      const request: FakeRequest = {
        method: init.method ?? 'GET',
        path: url.replace(/^.*\/api\/v1/, ''),
        body:
          typeof init.body === 'string'
            ? JSON.parse(init.body)
            : init.body instanceof Blob
              ? init.body
              : undefined,
        headers: (init.headers ?? {}) as Record<string, string>,
      }
      requests.push(request)
      const { status = 200, body, headers = {} } = handle(request)
      const noBody = status === 204 || body === undefined
      return Promise.resolve(
        new Response(noBody ? null : JSON.stringify(body), {
          status,
          headers: { 'Content-Type': 'application/json', ...headers },
        }),
      )
    }),
  )
  return requests
}

export function problem(status: number, detail: string): FakeResponse {
  return {
    status,
    body: { type: 'about:blank', title: 'Error', status, detail, request_id: 'req-123' },
    headers: { 'Content-Type': 'application/problem+json', 'X-Request-ID': 'req-123' },
  }
}

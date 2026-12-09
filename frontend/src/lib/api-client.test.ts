import { describe, expect, it, vi } from 'vitest'

import { fakeApi, problem } from '@/testing/fake-api'

import { ApiError, apiRequest } from './api-client'

describe('apiRequest', () => {
  it('sends JSON with the bearer token and returns the parsed body', async () => {
    const requests = fakeApi(() => ({ body: { ok: true } }))

    const result = await apiRequest<{ ok: boolean }>('/things', {
      method: 'POST',
      body: { a: 1 },
      token: 'secret',
    })

    expect(result).toEqual({ ok: true })
    expect(requests[0]).toMatchObject({
      method: 'POST',
      path: '/things',
      body: { a: 1 },
      headers: { Authorization: 'Bearer secret', 'Content-Type': 'application/json' },
    })
  })

  it('sends a Blob as-is with its own content type', async () => {
    const requests = fakeApi(() => ({ body: {} }))
    const photo = new Blob(['jpeg-bytes'], { type: 'image/jpeg' })

    await apiRequest('/extractions', { method: 'POST', body: photo })

    expect(requests[0]?.body).toBe(photo)
    expect(requests[0]?.headers['Content-Type']).toBe('image/jpeg')
  })

  it('returns undefined for 204 No Content', async () => {
    fakeApi(() => ({ status: 204 }))
    await expect(apiRequest('/things', { method: 'PUT' })).resolves.toBeUndefined()
  })

  it('throws the Problem Details message and request ID', async () => {
    fakeApi(() => problem(409, 'Name taken'))

    const error: unknown = await apiRequest('/things').catch((e: unknown) => e)

    expect(error).toBeInstanceOf(ApiError)
    expect(error).toMatchObject({ status: 409, message: 'Name taken', requestId: 'req-123' })
  })

  it('reports a network failure clearly', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(() => Promise.reject(new TypeError('Failed to fetch'))),
    )

    await expect(apiRequest('/things')).rejects.toMatchObject({ status: 0 })
  })
})

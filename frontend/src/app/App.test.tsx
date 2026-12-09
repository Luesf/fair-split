import { fireEvent, screen, waitFor } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'

import type { Bill, BillCreated, Extraction, Split } from '@/lib/api-types'
import { POLL_INTERVAL_MS } from '@/lib/query-keys'
import { loadAdminToken, saveAdminToken, saveParticipant } from '@/lib/tokens'
import { fakeApi, problem } from '@/testing/fake-api'
import { renderApp } from '@/testing/render'

// jsdom cannot decode images, so uploads skip the resize step in these tests.
vi.mock('@/lib/image', () => ({ resizeForUpload: (photo: Blob) => Promise.resolve(photo) }))

const ANA = 'a0000000-0000-0000-0000-000000000001'
const BEN = 'b0000000-0000-0000-0000-000000000002'
const PIZZA = 'c0000000-0000-0000-0000-000000000003'

function makeBill(overrides: Partial<Bill> = {}): Bill {
  return {
    title: 'Friday dinner',
    currency: 'USD',
    subtotal_cents: 3000,
    tax_cents: 0,
    tip_cents: 0,
    total_cents: 3000,
    status: 'open',
    version: 1,
    created_at: '2026-12-08T20:00:00Z',
    expires_at: '2027-01-07T20:00:00Z',
    items: [{ id: PIZZA, name: 'Pizza', price_cents: 3000, position: 0 }],
    participants: [
      { id: ANA, display_name: 'Ana', position: 0, is_picked: false, paid_cents: 0 },
      { id: BEN, display_name: 'Ben', position: 1, is_picked: true, paid_cents: 0 },
    ],
    claims: [],
    ...overrides,
  }
}

const emptySplit: Split = {
  version: 1,
  currency: 'USD',
  people: [],
  unclaimed: { items_cents: 3000, tax_cents: 0, tip_cents: 0, total_cents: 3000 },
  is_fully_claimed: false,
  settle_up_ready: false,
  transfers: [],
}

function fill(label: string | RegExp, value: string) {
  fireEvent.change(screen.getByLabelText(label), { target: { value } })
}

describe('creating a bill', () => {
  it('blocks saving until the numbers add up, then saves and opens the bill', async () => {
    const created: BillCreated = {
      share_token: 'tok',
      admin_token: 'admin-secret',
      bill: makeBill(),
    }
    const requests = fakeApi(({ method, path }) => {
      if (method === 'POST' && path === '/bills') return { status: 201, body: created }
      if (path === '/bills/tok') return { body: makeBill() }
      return { body: emptySplit }
    })
    renderApp('/')

    fill('Title', 'Friday dinner')
    fill('Item 1 name', 'Pizza')
    fill('Item 1 price', '30')
    fill('Total', '31')
    const save = screen.getByRole('button', { name: /save/i })

    expect(screen.getByText(/but the total is/)).toBeInTheDocument()
    expect(save).toBeDisabled()

    fill('Total', '30')
    expect(save).toBeEnabled()
    fireEvent.click(save)

    await screen.findByRole('heading', { name: 'Friday dinner' })
    const post = requests.find((r) => r.method === 'POST')
    expect(post?.body).toEqual({
      title: 'Friday dinner',
      currency: 'USD',
      items: [{ name: 'Pizza', price_cents: 3000 }],
      subtotal_cents: 3000,
      tax_cents: 0,
      tip_cents: 0,
      total_cents: 3000,
    })
    expect(post?.headers['Idempotency-Key']).toMatch(/^[0-9a-f-]{36}$/)
    expect(loadAdminToken('tok')).toBe('admin-secret')
  })

  it('shows the server error with its request ID', async () => {
    fakeApi(() => problem(422, 'Items differ from the subtotal'))
    renderApp('/')

    fill('Title', 'Dinner')
    fill('Item 1 name', 'Pizza')
    fill('Item 1 price', '30')
    fireEvent.click(screen.getByRole('button', { name: /save/i }))

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Items differ from the subtotal (request ID: req-123)',
    )
  })
})

describe('the bill page', () => {
  it('lets a friend pick a free name and claim an item with their token', async () => {
    let bill = makeBill()
    const requests = fakeApi(({ method, path }) => {
      if (method === 'POST' && path.endsWith('/select')) {
        bill = makeBill({
          participants: bill.participants.map((p) =>
            p.id === ANA ? { ...p, is_picked: true } : p,
          ),
        })
        return { body: { participant_token: 'ana-token', participant: bill.participants[0] } }
      }
      if (method === 'PUT') {
        bill = makeBill({ ...bill, claims: [{ item_id: PIZZA, participant_id: ANA }] })
        return { status: 204 }
      }
      if (path === '/bills/tok') return { body: bill }
      return { body: emptySplit }
    })
    renderApp('/b/tok')

    expect(await screen.findByRole('button', { name: "I'm Ben" })).toBeDisabled()
    fireEvent.click(screen.getByRole('button', { name: "I'm Ana" }))
    await screen.findByText(/You are/)

    fireEvent.click(screen.getByRole('checkbox'))

    await waitFor(() => {
      expect(requests.some((r) => r.method === 'PUT')).toBe(true)
    })
    const put = requests.find((r) => r.method === 'PUT')
    expect(put?.path).toBe(`/bills/tok/items/${PIZZA}/claims/${ANA}`)
    expect(put?.headers.Authorization).toBe('Bearer ana-token')
    await waitFor(() => {
      expect(screen.getByRole('checkbox')).toBeChecked()
    })
  })

  it('lets the organizer add people and claim for anyone with the admin token', async () => {
    saveAdminToken('tok', 'admin-secret')
    const requests = fakeApi(({ method, path }) => {
      if (method === 'POST' && path === '/bills/tok/participants') {
        return { status: 201, body: makeBill().participants[0] }
      }
      if (method === 'PUT') return { status: 204 }
      if (path === '/bills/tok') return { body: makeBill() }
      return { body: emptySplit }
    })
    renderApp('/b/tok')

    await screen.findByLabelText('Name')
    fill('Name', 'Cam')
    fireEvent.click(screen.getByRole('button', { name: 'Add' }))
    fireEvent.change(screen.getByLabelText('Claiming for'), { target: { value: BEN } })
    fireEvent.click(screen.getByRole('checkbox'))

    await waitFor(() => {
      expect(requests.some((r) => r.method === 'PUT')).toBe(true)
    })
    const add = requests.find((r) => r.method === 'POST')
    const put = requests.find((r) => r.method === 'PUT')
    expect(add?.body).toEqual({ display_name: 'Cam' })
    expect(add?.headers.Authorization).toBe('Bearer admin-secret')
    expect(put?.path).toBe(`/bills/tok/items/${PIZZA}/claims/${BEN}`)
    expect(put?.headers.Authorization).toBe('Bearer admin-secret')
  })

  it('shows the split and who pays whom', async () => {
    saveParticipant('tok', { participantId: ANA, token: 'ana-token' })
    const split: Split = {
      version: 1,
      currency: 'USD',
      people: [
        {
          participant_id: ANA,
          display_name: 'Ana',
          paid_cents: 3000,
          items_cents: 1500,
          tax_cents: 0,
          tip_cents: 0,
          total_cents: 1500,
        },
        {
          participant_id: BEN,
          display_name: 'Ben',
          paid_cents: 0,
          items_cents: 1500,
          tax_cents: 0,
          tip_cents: 0,
          total_cents: 1500,
        },
      ],
      unclaimed: { items_cents: 0, tax_cents: 0, tip_cents: 0, total_cents: 0 },
      is_fully_claimed: true,
      settle_up_ready: true,
      transfers: [{ from_participant_id: BEN, to_participant_id: ANA, amount_cents: 1500 }],
    }
    fakeApi(({ path }) => (path === '/bills/tok' ? { body: makeBill() } : { body: split }))
    renderApp('/b/tok')

    expect(await screen.findByText(/Ben pays Ana/)).toHaveTextContent('$15.00')
  })

  it("shows other people's claims after the next poll", async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true })
    try {
      let bill = makeBill()
      fakeApi(({ path }) => (path === '/bills/tok' ? { body: bill } : { body: emptySplit }))
      renderApp('/b/tok')
      expect(await screen.findByText('Unclaimed')).toBeInTheDocument()

      // Ben claims the pizza on his own phone.
      bill = makeBill({ version: 2, claims: [{ item_id: PIZZA, participant_id: BEN }] })
      await vi.advanceTimersByTimeAsync(POLL_INTERVAL_MS)

      expect(await screen.findByText('Ben')).toBeInTheDocument()
      expect(screen.queryByText('Unclaimed')).not.toBeInTheDocument()
    } finally {
      vi.useRealTimers()
    }
  })

  it('shows a clear message for an unknown link', async () => {
    fakeApi(() => problem(404, 'No bill exists for this link.'))
    renderApp('/b/nope')

    expect((await screen.findAllByRole('alert'))[0]).toHaveTextContent(
      'No bill exists for this link.',
    )
  })
})

describe('organizer controls', () => {
  function organizerApi(bill: Bill = makeBill()) {
    saveAdminToken('tok', 'admin-secret')
    return fakeApi(({ method, path }) => {
      if (method === 'GET' && path === '/bills/tok') return { body: bill }
      if (method === 'GET') return { body: emptySplit }
      if (method === 'PATCH' && path === '/bills/tok') return { body: bill }
      return { status: 204 }
    })
  }

  const writes = (requests: ReturnType<typeof fakeApi>) =>
    requests.filter((r) => r.method !== 'GET')

  it('records who paid the whole bill', async () => {
    const requests = organizerApi()
    renderApp('/b/tok')

    fireEvent.change(await screen.findByLabelText('Paid by'), { target: { value: ANA } })

    await waitFor(() => {
      expect(writes(requests)).toHaveLength(1)
    })
    const [patch] = writes(requests)
    expect(patch?.headers.Authorization).toBe('Bearer admin-secret')
    expect(patch?.body).toEqual({
      version: 1,
      payments: [{ participant_id: ANA, paid_cents: 3000 }],
    })
  })

  it('locks claims', async () => {
    const requests = organizerApi()
    renderApp('/b/tok')

    fireEvent.click(await screen.findByRole('button', { name: 'Lock claims' }))

    await waitFor(() => {
      expect(writes(requests)[0]?.body).toEqual({ version: 1, status: 'locked' })
    })
  })

  it('edits the receipt, keeping item ids and sending the starting version', async () => {
    const requests = organizerApi()
    renderApp('/b/tok')

    fireEvent.click(await screen.findByRole('button', { name: 'Edit receipt' }))
    fill('Title', 'Saturday lunch')
    fireEvent.click(screen.getByRole('button', { name: 'Save changes' }))

    await waitFor(() => {
      expect(writes(requests)).toHaveLength(1)
    })
    expect(writes(requests)[0]?.body).toEqual({
      version: 1,
      title: 'Saturday lunch',
      currency: 'USD',
      items: [{ id: PIZZA, name: 'Pizza', price_cents: 3000 }],
      subtotal_cents: 3000,
      tax_cents: 0,
      tip_cents: 0,
      total_cents: 3000,
    })
    expect(await screen.findByRole('button', { name: 'Edit receipt' })).toBeInTheDocument()
  })

  it('shows a version conflict and keeps the form open', async () => {
    saveAdminToken('tok', 'admin-secret')
    fakeApi(({ method, path }) => {
      if (method === 'PATCH') return problem(409, 'The bill changed since you loaded it.')
      return path === '/bills/tok' ? { body: makeBill() } : { body: emptySplit }
    })
    renderApp('/b/tok')

    fireEvent.click(await screen.findByRole('button', { name: 'Edit receipt' }))
    fireEvent.click(screen.getByRole('button', { name: 'Save changes' }))

    expect(await screen.findByText(/The bill changed since you loaded it/)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Save changes' })).toBeInTheDocument()
  })

  it('releases and removes people', async () => {
    vi.stubGlobal('confirm', () => true)
    const requests = organizerApi()
    renderApp('/b/tok')

    fireEvent.click(await screen.findByRole('button', { name: 'Release Ben' }))
    await waitFor(() => {
      expect(writes(requests)).toHaveLength(1)
    })
    fireEvent.click(screen.getByRole('button', { name: 'Remove Ana' }))
    await waitFor(() => {
      expect(writes(requests)).toHaveLength(2)
    })

    expect(writes(requests).map((r) => [r.method, r.path, r.body])).toEqual([
      ['PATCH', `/bills/tok/participants/${BEN}`, { release: true }],
      ['DELETE', `/bills/tok/participants/${ANA}`, undefined],
    ])
  })

  it('deletes the bill after confirming and goes home', async () => {
    const confirm = vi.fn(() => true)
    vi.stubGlobal('confirm', confirm)
    const requests = organizerApi()
    renderApp('/b/tok')

    fireEvent.click(await screen.findByRole('button', { name: 'Delete bill' }))

    expect(await screen.findByRole('heading', { name: 'New bill' })).toBeInTheDocument()
    expect(confirm).toHaveBeenCalledOnce()
    expect(writes(requests).map((r) => [r.method, r.path])).toEqual([['DELETE', '/bills/tok']])
  })

  it('does nothing when deleting is cancelled', async () => {
    vi.stubGlobal('confirm', () => false)
    const requests = organizerApi()
    renderApp('/b/tok')

    fireEvent.click(await screen.findByRole('button', { name: 'Delete bill' }))

    expect(writes(requests)).toEqual([])
  })

  it('is hidden from friends', async () => {
    fakeApi(({ path }) => (path === '/bills/tok' ? { body: makeBill() } : { body: emptySplit }))
    renderApp('/b/tok')

    expect(await screen.findByText('Friday dinner')).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Delete bill' })).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Release Ben' })).not.toBeInTheDocument()
  })
})

describe('scanning a receipt', () => {
  const extraction: Extraction = {
    currency: 'EUR',
    items: [
      { name: 'Margherita pizza', price_cents: 1800 },
      { name: 'Caesar salad', price_cents: 1200 },
    ],
    subtotal_cents: 3000,
    tax_cents: 270,
    tip_cents: null,
    total_cents: 3270,
  }

  function choosePhoto() {
    const photo = new File(['jpeg-bytes'], 'receipt.jpg', { type: 'image/jpeg' })
    fireEvent.change(screen.getByLabelText('Receipt photo'), { target: { files: [photo] } })
    return photo
  }

  it('fills the form with what was read, for the person to check', async () => {
    const requests = fakeApi(() => ({ body: extraction }))
    renderApp('/')

    const photo = choosePhoto()

    expect(await screen.findByRole('heading', { name: 'Check the receipt' })).toBeInTheDocument()
    expect(requests[0]).toMatchObject({ method: 'POST', path: '/extractions', body: photo })
    expect(screen.getByDisplayValue('Margherita pizza')).toBeInTheDocument()
    expect(screen.getByDisplayValue('Caesar salad')).toBeInTheDocument()
    expect(screen.getByLabelText('Currency')).toHaveValue('EUR')
    expect(screen.getByLabelText('Subtotal')).toHaveValue('30.00')
    expect(screen.getByLabelText('Tax')).toHaveValue('2.70')
    expect(screen.getByLabelText('Total')).toHaveValue('32.70')
    // The AI never saves anything: the person still has to give it a title and save.
    expect(screen.getByRole('button', { name: 'Save and get the link' })).toBeDisabled()
    fill('Title', 'Pizza night')
    expect(screen.getByRole('button', { name: 'Save and get the link' })).toBeEnabled()
  })

  it('shows a mismatch the AI read, instead of hiding it', async () => {
    fakeApi(() => ({ body: { ...extraction, total_cents: 3300 } }))
    renderApp('/')

    choosePhoto()

    expect(await screen.findByText(/but the total is/)).toBeInTheDocument()
  })

  it('offers typing it in when reading fails', async () => {
    fakeApi(() => problem(502, 'The receipt could not be read right now. Please type it in.'))
    renderApp('/')

    choosePhoto()

    expect(await screen.findByRole('alert')).toHaveTextContent('could not be read right now')
    expect(screen.getByText(/type the receipt in below/)).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: 'New bill' })).toBeInTheDocument()
  })
})

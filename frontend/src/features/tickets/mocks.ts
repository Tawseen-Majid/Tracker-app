import { http, HttpResponse } from 'msw'

export const mockTickets = [
  {
    id: 1,
    project_id: 1,
    number: 1,
    title: 'Fix login bug',
    description: 'Users cannot log in',
    type: 'bug',
    priority: 'urgent',
    labels: ['auth'],
    due_date: null,
    reporter_id: 1,
    created_at: '2026-01-01T00:00:00Z',
    updated_at: '2026-01-01T00:00:00Z',
  },
  {
    id: 2,
    project_id: 1,
    number: 2,
    title: 'Write docs',
    description: '',
    type: 'task',
    priority: 'low',
    labels: [],
    due_date: null,
    reporter_id: 2,
    created_at: '2026-01-02T00:00:00Z',
    updated_at: '2026-01-02T00:00:00Z',
  },
]

export const handlers = [
  http.get('/api/v1/projects/:pid/tickets', ({ request }) => {
    const url = new URL(request.url)
    let items = [...mockTickets]
    const q = url.searchParams.get('q')?.toLowerCase()
    const ids = url.searchParams.get('ids')
    if (q) items = items.filter((t) => t.title.toLowerCase().includes(q))
    if (ids) items = items.filter((t) => ids.split(',').includes(String(t.id)))
    const type = url.searchParams.get('type')
    if (type) items = items.filter((t) => t.type === type)
    return HttpResponse.json({ items, total: items.length, page: 1, page_size: 10 })
  }),
  http.post('/api/v1/projects/:pid/tickets', async ({ request, params }) => {
    const b = (await request.json()) as object
    const t = {
      ...mockTickets[0],
      ...b,
      id: mockTickets.length + 1,
      number: mockTickets.length + 1,
      project_id: Number(params.pid),
    }
    mockTickets.push(t)
    return HttpResponse.json(t, { status: 201 })
  }),
  http.get('/api/v1/tickets/:id', ({ params }) => {
    const t = mockTickets.find((x) => String(x.id) === params.id)
    return t
      ? HttpResponse.json(t)
      : HttpResponse.json(
          { error: { code: 'not_found', message: 'Ticket not found' } },
          { status: 404 },
        )
  }),
  http.patch('/api/v1/tickets/:id', async ({ request, params }) => {
    const t = mockTickets.find((x) => String(x.id) === params.id) ?? mockTickets[0]
    return HttpResponse.json({ ...t, ...((await request.json()) as object) })
  }),
  http.delete('/api/v1/tickets/:id', () => new HttpResponse(null, { status: 204 })),
]

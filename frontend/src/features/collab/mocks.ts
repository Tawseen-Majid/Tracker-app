import { http, HttpResponse } from 'msw'

export const handlers = [
  http.get('/api/v1/tickets/:id/assignee', ({ params }) =>
    HttpResponse.json({ ticket_id: Number(params.id), assignee_id: params.id === '1' ? 2 : null }),
  ),
  http.put('/api/v1/tickets/:id/assignee', async ({ request, params }) =>
    HttpResponse.json({
      ticket_id: Number(params.id),
      assignee_id: ((await request.json()) as any).user_id,
    }),
  ),
  http.get('/api/v1/tickets/:id/comments', () =>
    HttpResponse.json([
      {
        id: 1,
        ticket_id: 1,
        author_id: 1,
        body: 'First!',
        created_at: '2026-01-01T10:00:00Z',
        edited_at: null,
      },
      {
        id: 2,
        ticket_id: 1,
        author_id: 2,
        body: 'Looks good',
        created_at: '2026-01-01T11:00:00Z',
        edited_at: null,
      },
    ]),
  ),
  http.post('/api/v1/tickets/:id/comments', async ({ request }) =>
    HttpResponse.json(
      {
        id: 3,
        ticket_id: 1,
        author_id: 1,
        created_at: '',
        edited_at: null,
        ...((await request.json()) as object),
      },
      { status: 201 },
    ),
  ),
  http.patch('/api/v1/comments/:id', async ({ request }) =>
    HttpResponse.json(await request.json()),
  ),
  http.delete('/api/v1/comments/:id', () => new HttpResponse(null, { status: 204 })),
  http.get('/api/v1/tickets/:id/activity', () =>
    HttpResponse.json([
      {
        id: 2,
        project_id: 1,
        ticket_id: 1,
        actor_id: 1,
        action: 'ticket.assigned',
        payload: { assignee_id: 2 },
        created_at: '2026-01-01T12:00:00Z',
      },
      {
        id: 1,
        project_id: 1,
        ticket_id: 1,
        actor_id: 1,
        action: 'ticket.created',
        payload: { title: 'Fix login bug' },
        created_at: '2026-01-01T09:00:00Z',
      },
    ]),
  ),
  http.get('/api/v1/projects/:pid/activity', () =>
    HttpResponse.json({
      items: [
        {
          id: 1,
          project_id: 1,
          ticket_id: 1,
          actor_id: 1,
          action: 'ticket.created',
          payload: { title: 'Fix login bug' },
          created_at: '2026-01-01T09:00:00Z',
        },
      ],
      total: 1,
      page: 1,
      page_size: 20,
    }),
  ),
  http.get('/api/v1/me/assigned', ({ request }) => {
    const status = new URL(request.url).searchParams.get('status')
    const rows = [{ ticket_id: 1, project_id: 1, status: 'To Do' }]
    return HttpResponse.json(status ? rows.filter((r) => r.status === status) : rows)
  }),
  http.get('/api/v1/projects/:pid/assignees', () =>
    HttpResponse.json([{ ticket_id: 1, assignee_id: 2 }]),
  ),
  http.get('/api/v1/projects/:pid/stats', () =>
    HttpResponse.json({
      total: 3,
      unassigned: 1,
      per_assignee: [{ assignee_id: 2, count: 2 }],
      per_priority: [
        { priority: 'urgent', count: 1 },
        { priority: 'low', count: 2 },
      ],
    }),
  ),
]

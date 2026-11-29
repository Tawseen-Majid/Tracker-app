import { http, HttpResponse } from 'msw'

const projects = [
  {
    id: 1,
    key: 'TRK',
    name: 'Tracker',
    description: 'Demo project',
    created_by: 1,
    created_at: '2026-01-01T00:00:00Z',
    my_role: 'admin',
  },
]
const members = [
  { user_id: 1, role: 'admin' },
  { user_id: 2, role: 'member' },
]

export const handlers = [
  http.get('/api/v1/projects', () => HttpResponse.json(projects)),
  http.post('/api/v1/projects', async ({ request }) => {
    const b = (await request.json()) as { key: string; name: string; description: string }
    const p = { ...projects[0], ...b, id: projects.length + 1 }
    projects.push(p)
    return HttpResponse.json(p, { status: 201 })
  }),
  http.get('/api/v1/projects/:id', ({ params }) =>
    HttpResponse.json(projects.find((p) => String(p.id) === params.id) ?? projects[0]),
  ),
  http.patch('/api/v1/projects/:id', async ({ request }) =>
    HttpResponse.json({ ...projects[0], ...((await request.json()) as object) }),
  ),
  http.delete('/api/v1/projects/:id', () => new HttpResponse(null, { status: 204 })),
  http.get('/api/v1/projects/:id/members', () => HttpResponse.json(members)),
  http.post('/api/v1/projects/:id/members', async ({ request }) =>
    HttpResponse.json(await request.json(), { status: 201 }),
  ),
  http.patch('/api/v1/projects/:id/members/:uid', async ({ request, params }) =>
    HttpResponse.json({ user_id: Number(params.uid), ...((await request.json()) as object) }),
  ),
  http.delete('/api/v1/projects/:id/members/:uid', () => new HttpResponse(null, { status: 204 })),
]

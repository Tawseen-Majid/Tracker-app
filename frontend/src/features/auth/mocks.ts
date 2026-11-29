import { http, HttpResponse } from 'msw'

const users = [
  { id: 1, email: 'ann@example.com', name: 'Ann Admin' },
  { id: 2, email: 'bob@example.com', name: 'Bob Builder' },
]

export const handlers = [
  http.post('/api/v1/auth/login', () =>
    HttpResponse.json({ access_token: 'mock-token', token_type: 'bearer', user: users[0] }),
  ),
  http.post('/api/v1/auth/register', () => HttpResponse.json(users[0], { status: 201 })),
  http.get('/api/v1/users/me', () => HttpResponse.json(users[0])),
  http.patch('/api/v1/users/me', async ({ request }) =>
    HttpResponse.json({ ...users[0], ...((await request.json()) as object) }),
  ),
  http.get('/api/v1/users', ({ request }) => {
    const url = new URL(request.url)
    const ids = url.searchParams.get('ids')
    if (ids) return HttpResponse.json(users.filter((u) => ids.split(',').includes(String(u.id))))
    const q = (url.searchParams.get('q') ?? '').toLowerCase()
    return HttpResponse.json(users.filter((u) => u.name.toLowerCase().includes(q)))
  }),
]

import { http, HttpResponse } from 'msw'

export const mockBoard = () => ({
  columns: [
    {
      id: 1,
      name: 'To Do',
      position: 0,
      cards: [
        { ticket_id: 1, position: 0 },
        { ticket_id: 2, position: 1 },
      ],
    },
    { id: 2, name: 'In Progress', position: 1, cards: [] },
    { id: 3, name: 'Done', position: 2, cards: [] },
  ],
})

export const handlers = [
  http.get('/api/v1/projects/:pid/board', () => HttpResponse.json(mockBoard())),
  http.patch('/api/v1/cards/:tid', async ({ request, params }) =>
    HttpResponse.json({ ticket_id: Number(params.tid), ...((await request.json()) as object) }),
  ),
  http.post('/api/v1/projects/:pid/columns', async ({ request }) =>
    HttpResponse.json(
      { id: 99, position: 3, cards: [], ...((await request.json()) as object) },
      { status: 201 },
    ),
  ),
  http.patch('/api/v1/projects/:pid/columns/:cid', async ({ request }) =>
    HttpResponse.json(await request.json()),
  ),
  http.delete('/api/v1/projects/:pid/columns/:cid', () => new HttpResponse(null, { status: 204 })),
]

import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { server } from '../../../test/server'
import { renderWithProviders } from '../../../test/utils'
import { registerSlot } from '../../../shared/slots'
import { handlers as projectHandlers } from '../../projects/mocks'
import { handlers as ticketHandlers } from '../../tickets/mocks'
import { handlers } from '../mocks'
import { applyMove, findCard, resolveDrop } from '../moves'
import BoardPage from '../pages/BoardPage'

registerSlot(
  'board-card-badge',
  ({ ticketId, projectId }: { ticketId: number; projectId: number }) => (
    <i>
      badge{ticketId}-{projectId}
    </i>
  ),
)
const route = { route: '/projects/1/board', path: '/projects/:id/board' }

const cols = () => [
  {
    id: 1,
    name: 'A',
    position: 0,
    cards: [
      { ticket_id: 10, position: 0 },
      { ticket_id: 11, position: 1 },
    ],
  },
  { id: 2, name: 'B', position: 1, cards: [{ ticket_id: 12, position: 0 }] },
]

describe('move helpers', () => {
  it('moves across columns and renumbers', () => {
    const r = applyMove(cols(), 10, 2, 0)
    expect(r[0].cards).toEqual([{ ticket_id: 11, position: 0 }])
    expect(r[1].cards).toEqual([
      { ticket_id: 10, position: 0 },
      { ticket_id: 12, position: 1 },
    ])
  })
  it('reorders within a column and clamps the position', () => {
    const r = applyMove(cols(), 10, 1, 99)
    expect(r[0].cards.map((c) => c.ticket_id)).toEqual([11, 10])
    expect(applyMove(cols(), 10, 777, 0)).toEqual(cols())
  })
  it('resolves drop targets', () => {
    expect(resolveDrop(cols(), 'col-2')).toEqual({ columnId: 2, position: 1 })
    expect(resolveDrop(cols(), 'card-11')).toEqual({ columnId: 1, position: 1 })
    expect(resolveDrop(cols(), 'col-9')).toBeNull()
    expect(resolveDrop(cols(), 'card-99')).toBeNull()
    expect(resolveDrop(cols(), 'weird')).toBeNull()
    expect(findCard(cols(), 12)).toEqual({ columnId: 2, position: 0 })
    expect(findCard(cols(), 5)).toBeNull()
  })
})

describe('board page', () => {
  beforeEach(() => server.use(...handlers, ...ticketHandlers, ...projectHandlers))

  it('renders columns, cards and the card badge slot', async () => {
    renderWithProviders(<BoardPage />, route)
    expect(await screen.findByText('#1 Fix login bug')).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: /In Progress/ })).toBeInTheDocument()
    expect(screen.getByText('badge1-1')).toBeInTheDocument()
  })

  it('moves a card optimistically', async () => {
    let body: any
    server.use(
      http.patch('/api/v1/cards/1', async ({ request }) => {
        body = await request.json()
        return HttpResponse.json({})
      }),
    )
    renderWithProviders(<BoardPage />, route)
    await userEvent.selectOptions(await screen.findByLabelText('Move #1 to column'), '2')
    const doing = screen.getByRole('heading', { name: /In Progress/ }).closest('section')!
    expect(await within(doing).findByText('#1 Fix login bug')).toBeInTheDocument()
    await waitFor(() => expect(body).toEqual({ column_id: 2, position: 0 }))
  })

  it('rolls back and shows an error when the move is refused', async () => {
    server.use(
      http.patch('/api/v1/cards/1', () =>
        HttpResponse.json(
          { error: { code: 'forbidden', message: 'Viewers cannot move cards' } },
          { status: 403 },
        ),
      ),
    )
    renderWithProviders(<BoardPage />, route)
    await userEvent.selectOptions(await screen.findByLabelText('Move #1 to column'), '2')
    expect(await screen.findByText('Viewers cannot move cards')).toBeInTheDocument()
    const todo = screen.getByRole('heading', { name: /To Do/ }).closest('section')!
    await waitFor(() => expect(within(todo).getByText('#1 Fix login bug')).toBeInTheDocument())
  })

  it('lets admins add, rename and delete columns', async () => {
    const calls: string[] = []
    server.use(
      http.post('/api/v1/projects/1/columns', async ({ request }) => {
        calls.push('add:' + ((await request.json()) as any).name)
        return HttpResponse.json({}, { status: 201 })
      }),
      http.patch('/api/v1/projects/1/columns/2', async ({ request }) => {
        calls.push('rename:' + ((await request.json()) as any).name)
        return HttpResponse.json({})
      }),
      http.delete('/api/v1/projects/1/columns/3', () => {
        calls.push('delete')
        return new HttpResponse(null, { status: 204 })
      }),
    )
    renderWithProviders(<BoardPage />, route)
    await userEvent.type(await screen.findByLabelText('New column name'), 'QA')
    await userEvent.click(screen.getByRole('button', { name: 'Add column' }))
    await waitFor(() => expect(calls).toContain('add:QA'))
    await userEvent.click(screen.getByRole('button', { name: 'Rename In Progress' }))
    const input = screen.getByLabelText('Column name')
    await userEvent.clear(input)
    await userEvent.type(input, 'Doing{Enter}')
    await waitFor(() => expect(calls).toContain('rename:Doing'))
    await userEvent.click(screen.getByRole('button', { name: 'Delete Done' }))
    await waitFor(() => expect(calls).toContain('delete'))
  })

  it('surfaces a refused column delete', async () => {
    server.use(
      http.delete('/api/v1/projects/1/columns/1', () =>
        HttpResponse.json(
          { error: { code: 'column_not_empty', message: 'Column still has cards' } },
          { status: 409 },
        ),
      ),
    )
    renderWithProviders(<BoardPage />, route)
    await userEvent.click(await screen.findByRole('button', { name: 'Delete To Do' }))
    expect(await screen.findByText('Column still has cards')).toBeInTheDocument()
  })

  it('hides move and admin controls from viewers', async () => {
    server.use(
      http.get('/api/v1/projects/1', () =>
        HttpResponse.json({
          id: 1,
          key: 'T',
          name: 'T',
          description: '',
          created_by: 1,
          created_at: '',
          my_role: 'viewer',
        }),
      ),
    )
    renderWithProviders(<BoardPage />, route)
    await screen.findByText('#1 Fix login bug')
    expect(screen.queryByLabelText('Move #1 to column')).not.toBeInTheDocument()
    expect(screen.queryByLabelText('New column name')).not.toBeInTheDocument()
  })

  it('shows an error when the board cannot load', async () => {
    server.use(
      http.get('/api/v1/projects/1/board', () =>
        HttpResponse.json(
          { error: { code: 'not_found', message: 'Project not found' } },
          { status: 404 },
        ),
      ),
    )
    renderWithProviders(<BoardPage />, route)
    expect(await screen.findByText('Project not found')).toBeInTheDocument()
  })
})

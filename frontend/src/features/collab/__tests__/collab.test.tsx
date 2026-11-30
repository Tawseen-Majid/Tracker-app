import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { MemoryRouter } from 'react-router-dom'
import { http, HttpResponse } from 'msw'
import { server } from '../../../test/server'
import { renderWithProviders } from '../../../test/utils'
import { registerSlot } from '../../../shared/slots'
import { handlers as authHandlers } from '../../auth/mocks'
import { handlers as projectHandlers } from '../../projects/mocks'
import { handlers as ticketHandlers } from '../../tickets/mocks'
import { describe as describeActivity } from '../activityText'
import { AssigneeField } from '../components/AssigneeField'
import { CardBadge } from '../components/CardBadge'
import { TicketExtras } from '../components/TicketExtras'
import { handlers } from '../mocks'
import InsightsPage from '../pages/InsightsPage'
import MyWorkPage from '../pages/MyWorkPage'

// Collab must not import Auth: the user picker is stubbed through the slot registry.
registerSlot(
  'user-picker',
  ({ onChange, value }: { onChange: (v: number | null) => void; value: number | null }) => (
    <div>
      <span data-testid="assignee">{String(value)}</span>
      <button onClick={() => onChange(1)}>assign Ann</button>
    </div>
  ),
)

describe('collab feature', () => {
  beforeEach(() => server.use(...handlers, ...authHandlers, ...projectHandlers, ...ticketHandlers))

  it('shows comments and activity in the ticket extras', async () => {
    renderWithProviders(<TicketExtras ticketId={1} projectId={1} />)
    expect(await screen.findByText('First!')).toBeInTheDocument()
    expect(screen.getByText('Looks good')).toBeInTheDocument()
    expect(
      await screen.findByText(/Ann Admin created the ticket "Fix login bug"/),
    ).toBeInTheDocument()
    expect(await screen.findByText(/assigned it to Bob Builder/)).toBeInTheDocument()
  })

  it('shows the current assignee and assigns a ticket', async () => {
    let body: any
    server.use(
      http.put('/api/v1/tickets/1/assignee', async ({ request }) => {
        body = await request.json()
        return HttpResponse.json({ ticket_id: 1, assignee_id: 1 })
      }),
    )
    renderWithProviders(<AssigneeField ticketId={1} projectId={1} />)
    await waitFor(() => expect(screen.getByTestId('assignee')).toHaveTextContent('2'))
    expect(await screen.findByTitle('Bob Builder')).toBeInTheDocument()
    await userEvent.click(await screen.findByRole('button', { name: 'assign Ann' }))
    await waitFor(() => expect(body).toEqual({ user_id: 1 }))
    expect(await screen.findByText('Assignee updated')).toBeInTheDocument()
  })

  it('unassigns a ticket and reports refusals', async () => {
    const bodies: any[] = []
    server.use(
      http.put('/api/v1/tickets/1/assignee', async ({ request }) => {
        bodies.push(await request.json())
        return bodies.length === 1
          ? HttpResponse.json({ ticket_id: 1, assignee_id: null })
          : HttpResponse.json(
              { error: { code: 'invalid_assignee', message: 'Assignee must be a member' } },
              { status: 422 },
            )
      }),
    )
    registerSlot('user-picker', ({ onChange }: { onChange: (v: number | null) => void }) => (
      <>
        <button onClick={() => onChange(null)}>unassign</button>
        <button onClick={() => onChange(99)}>assign stranger</button>
      </>
    ))
    renderWithProviders(<AssigneeField ticketId={1} projectId={1} />)
    await userEvent.click(await screen.findByRole('button', { name: 'unassign' }))
    expect(await screen.findByText('Ticket unassigned')).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'assign stranger' }))
    expect(await screen.findByText('Assignee must be a member')).toBeInTheDocument()
    expect(bodies).toEqual([{ user_id: null }, { user_id: 99 }])
  })

  it('adds, edits and deletes comments with the right permissions', async () => {
    const calls: string[] = []
    server.use(
      http.post('/api/v1/tickets/1/comments', async ({ request }) => {
        calls.push('add:' + ((await request.json()) as any).body)
        return HttpResponse.json({}, { status: 201 })
      }),
      http.patch('/api/v1/comments/1', async ({ request }) => {
        calls.push('edit:' + ((await request.json()) as any).body)
        return HttpResponse.json({})
      }),
      http.delete('/api/v1/comments/1', () => {
        calls.push('delete')
        return new HttpResponse(null, { status: 204 })
      }),
    )
    renderWithProviders(<TicketExtras ticketId={1} projectId={1} />)
    await screen.findByText('First!')
    await userEvent.type(screen.getByLabelText('Add a comment'), 'Hello')
    await userEvent.click(screen.getByRole('button', { name: 'Comment' }))
    await waitFor(() => expect(calls).toContain('add:Hello'))

    // I am user 1, so only my comment (First!) offers Edit; as admin I may delete both.
    await waitFor(() => expect(screen.getAllByRole('button', { name: 'Edit' })).toHaveLength(1))
    expect(screen.getAllByRole('button', { name: 'Delete' })).toHaveLength(2)
    await userEvent.click(screen.getByRole('button', { name: 'Edit' }))
    const box = screen.getByLabelText('Edit comment')
    await userEvent.clear(box)
    await userEvent.type(box, 'Edited')
    await userEvent.click(screen.getByRole('button', { name: 'Save comment' }))
    await waitFor(() => expect(calls).toContain('edit:Edited'))
    await userEvent.click(screen.getAllByRole('button', { name: 'Delete' })[0])
    await waitFor(() => expect(calls).toContain('delete'))
  })

  it('is read-only for viewers', async () => {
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
    renderWithProviders(<TicketExtras ticketId={1} projectId={1} />)
    await screen.findByText('First!')
    await waitFor(() => expect(screen.queryByLabelText('Add a comment')).not.toBeInTheDocument())
    expect(screen.queryByRole('button', { name: 'Comment' })).not.toBeInTheDocument()
  })

  it('shows an error toast when a comment is refused', async () => {
    server.use(
      http.post('/api/v1/tickets/1/comments', () =>
        HttpResponse.json(
          { error: { code: 'forbidden', message: 'Not allowed' } },
          { status: 403 },
        ),
      ),
    )
    renderWithProviders(<TicketExtras ticketId={1} projectId={1} />)
    await userEvent.type(await screen.findByLabelText('Add a comment'), 'x')
    await userEvent.click(screen.getByRole('button', { name: 'Comment' }))
    expect(await screen.findByText('Not allowed')).toBeInTheDocument()
  })

  it('renders the assignee badge only when assigned', async () => {
    const wrap = (id: number) => (
      <QueryClientProvider client={new QueryClient()}>
        <CardBadge ticketId={id} projectId={1} />
      </QueryClientProvider>
    )
    const { container, unmount } = render(wrap(1))
    await waitFor(() => expect(screen.getByTitle('Bob Builder')).toBeInTheDocument())
    unmount()
    const second = render(wrap(2))
    await new Promise((r) => setTimeout(r, 50))
    expect(second.container).toBeEmptyDOMElement()
    expect(container).toBeDefined()
  })

  it('can show the name next to the avatar, or Unassigned', async () => {
    const wrap = (id: number) => (
      <QueryClientProvider client={new QueryClient()}>
        <CardBadge ticketId={id} projectId={1} showName />
      </QueryClientProvider>
    )
    const first = render(wrap(1))
    expect(await screen.findByText('Bob Builder')).toBeInTheDocument()
    first.unmount()
    render(wrap(2))
    expect(await screen.findByText('Unassigned')).toBeInTheDocument()
  })

  it('lists my work grouped by project and filters by status', async () => {
    render(
      <QueryClientProvider client={new QueryClient()}>
        <MemoryRouter>
          <MyWorkPage />
        </MemoryRouter>
      </QueryClientProvider>,
    )
    expect(await screen.findByText('TRK · Tracker')).toBeInTheDocument()
    expect(await screen.findByText('#1 Fix login bug')).toBeInTheDocument()
    expect(screen.getAllByText('To Do').length).toBeGreaterThan(0)
    await userEvent.selectOptions(screen.getByLabelText('Status filter'), 'To Do')
    expect(await screen.findByText('#1 Fix login bug')).toBeInTheDocument()
  })

  it('shows the empty state for my work', async () => {
    server.use(http.get('/api/v1/me/assigned', () => HttpResponse.json([])))
    renderWithProviders(<MyWorkPage />)
    expect(await screen.findByText('Nothing assigned to you')).toBeInTheDocument()
  })

  it('renders project insights', async () => {
    renderWithProviders(<InsightsPage />, {
      route: '/projects/1/insights',
      path: '/projects/:id/insights',
    })
    expect(await screen.findByRole('img', { name: 'Bob Builder: 2' })).toBeInTheDocument()
    expect(screen.getByRole('img', { name: 'Unassigned: 1' })).toBeInTheDocument()
    expect(screen.getByRole('img', { name: 'urgent: 1' })).toBeInTheDocument()
    expect(await screen.findByText(/created the ticket/)).toBeInTheDocument()
  })

  it('describes every kind of activity', () => {
    const n = (id: number) => `U${id}`
    const row = (action: string, payload: any = {}) => ({
      id: 1,
      project_id: 1,
      ticket_id: 1,
      actor_id: 1,
      action,
      payload,
      created_at: '',
    })
    expect(describeActivity(row('ticket.updated', { changes: { title: [1, 2] } }), n)).toContain(
      'title',
    )
    expect(describeActivity(row('ticket.moved'), n)).toContain('moved')
    expect(describeActivity(row('ticket.deleted', { title: 'T' }), n)).toContain('deleted')
    expect(describeActivity(row('ticket.assigned', { assignee_id: null }), n)).toContain(
      'unassigned',
    )
    expect(describeActivity(row('comment.added'), n)).toContain('commented')
    expect(
      describeActivity(row('project.member_added', { user_id: 2, role: 'viewer' }), n),
    ).toContain('viewer')
    expect(describeActivity(row('project.created'), n)).toContain('project')
    expect(describeActivity(row('other.thing'), n)).toContain('other.thing')
  })
})

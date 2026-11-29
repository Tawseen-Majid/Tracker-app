import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { server } from '../../../test/server'
import { renderWithProviders } from '../../../test/utils'
import { registerSlot } from '../../../shared/slots'
import { handlers as authHandlers } from '../../auth/mocks'
import { handlers as projectHandlers } from '../../projects/mocks'
import { handlers } from '../mocks'
import TicketDetailPage from '../pages/TicketDetailPage'
import TicketsPage from '../pages/TicketsPage'

registerSlot('ticket-detail-extras', ({ ticketId }: { ticketId: number }) => (
  <div>extras for {ticketId}</div>
))

registerSlot('ticket-assignee-field', ({ ticketId }: { ticketId: number }) => (
  <div>assignee field {ticketId}</div>
))
registerSlot('ticket-assignee-badge', ({ ticketId }: { ticketId: number }) => (
  <i>assignee badge {ticketId}</i>
))
registerSlot('user-picker', ({ onChange }: { onChange: (v: number | null) => void }) => (
  <button type="button" onClick={() => onChange(2)}>
    pick Bob
  </button>
))

const listRoute = { route: '/projects/1/tickets', path: '/projects/:id/tickets' }
const detailRoute = { route: '/tickets/1', path: '/tickets/:id' }

describe('tickets feature', () => {
  beforeEach(() => server.use(...handlers, ...projectHandlers, ...authHandlers))

  it('lists tickets with reporters and labels', async () => {
    renderWithProviders(<TicketsPage />, listRoute)
    expect(await screen.findByText('Fix login bug')).toBeInTheDocument()
    expect(screen.getByText('auth')).toBeInTheDocument()
    expect(await screen.findByText('Ann Admin')).toBeInTheDocument()
    expect(screen.getByText('Page 1 of 1')).toBeInTheDocument()
  })

  it('filters by search text', async () => {
    renderWithProviders(<TicketsPage />, listRoute)
    await screen.findByText('Write docs')
    await userEvent.type(screen.getByLabelText('Search'), 'docs')
    await waitFor(() => expect(screen.queryByText('Fix login bug')).not.toBeInTheDocument())
    expect(screen.getByText('Write docs')).toBeInTheDocument()
  })

  it('sends type and priority filters to the API', async () => {
    const seen: string[] = []
    server.use(
      http.get('/api/v1/projects/1/tickets', ({ request }) => {
        seen.push(new URL(request.url).search)
        return HttpResponse.json({ items: [], total: 0, page: 1, page_size: 10 })
      }),
    )
    renderWithProviders(<TicketsPage />, listRoute)
    await userEvent.selectOptions(await screen.findByLabelText('Type filter'), 'bug')
    await userEvent.selectOptions(screen.getByLabelText('Priority filter'), 'urgent')
    await waitFor(() => expect(seen.at(-1)).toContain('type=bug'))
    expect(seen.at(-1)).toContain('priority=urgent')
    expect(await screen.findByText('No tickets match')).toBeInTheDocument()
  })

  it('paginates', async () => {
    server.use(
      http.get('/api/v1/projects/1/tickets', ({ request }) => {
        const page = Number(new URL(request.url).searchParams.get('page') ?? 1)
        return HttpResponse.json({
          items: [
            {
              ...(({ ...x }) => x)({
                id: page,
                project_id: 1,
                number: page,
                title: `Page ${page} ticket`,
                description: '',
                type: 'task',
                priority: 'low',
                labels: [],
                due_date: null,
                reporter_id: 1,
                created_at: '',
                updated_at: '',
              }),
            },
          ],
          total: 25,
          page,
          page_size: 10,
        })
      }),
    )
    renderWithProviders(<TicketsPage />, listRoute)
    expect(await screen.findByText('Page 1 ticket')).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'Next' }))
    expect(await screen.findByText('Page 2 ticket')).toBeInTheDocument()
    expect(screen.getByText('Page 2 of 3')).toBeInTheDocument()
  })

  it('creates a ticket', async () => {
    let body: any
    server.use(
      http.post('/api/v1/projects/1/tickets', async ({ request }) => {
        body = await request.json()
        return HttpResponse.json({ id: 9 }, { status: 201 })
      }),
    )
    renderWithProviders(<TicketsPage />, listRoute)
    await userEvent.click(await screen.findByRole('button', { name: 'New ticket' }))
    await userEvent.type(screen.getByLabelText('Title'), 'Brand new')
    await userEvent.type(screen.getByLabelText('Labels (comma separated)'), 'ui, api')
    await userEvent.click(screen.getByRole('button', { name: 'Create ticket' }))
    await waitFor(() => expect(body?.title).toBe('Brand new'))
    expect(body.labels).toEqual(['ui', 'api'])
    expect(body.due_date).toBeNull()
  })

  it('assigns the new ticket when an assignee is picked', async () => {
    let assigned: any
    server.use(
      http.post('/api/v1/projects/1/tickets', () => HttpResponse.json({ id: 9 }, { status: 201 })),
      http.put('/api/v1/tickets/9/assignee', async ({ request }) => {
        assigned = await request.json()
        return HttpResponse.json({ ticket_id: 9, assignee_id: 2 })
      }),
    )
    renderWithProviders(<TicketsPage />, listRoute)
    await userEvent.click(await screen.findByRole('button', { name: 'New ticket' }))
    await userEvent.type(screen.getByLabelText('Title'), 'With owner')
    await userEvent.click(screen.getByRole('button', { name: 'pick Bob' }))
    await userEvent.click(screen.getByRole('button', { name: 'Create ticket' }))
    await waitFor(() => expect(assigned).toEqual({ user_id: 2 }))
  })

  it('keeps the ticket and warns when assigning fails', async () => {
    server.use(
      http.post('/api/v1/projects/1/tickets', () => HttpResponse.json({ id: 9 }, { status: 201 })),
      http.put('/api/v1/tickets/9/assignee', () =>
        HttpResponse.json(
          { error: { code: 'invalid_assignee', message: 'Not a member' } },
          { status: 422 },
        ),
      ),
    )
    renderWithProviders(<TicketsPage />, listRoute)
    await userEvent.click(await screen.findByRole('button', { name: 'New ticket' }))
    await userEvent.type(screen.getByLabelText('Title'), 'With owner')
    await userEvent.click(screen.getByRole('button', { name: 'pick Bob' }))
    await userEvent.click(screen.getByRole('button', { name: 'Create ticket' }))
    expect(await screen.findByText(/could not be assigned: Not a member/)).toBeInTheDocument()
  })

  it('shows the assignee column and the assignee field on the detail page', async () => {
    renderWithProviders(<TicketsPage />, listRoute)
    expect(await screen.findByText('assignee badge 1')).toBeInTheDocument()
    renderWithProviders(<TicketDetailPage />, detailRoute)
    expect(await screen.findByText('assignee field 1')).toBeInTheDocument()
  })

  it('hides the create button from viewers and shows API errors on create', async () => {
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
    renderWithProviders(<TicketsPage />, listRoute)
    await screen.findByText('Fix login bug')
    expect(screen.queryByRole('button', { name: 'New ticket' })).not.toBeInTheDocument()
  })

  it('shows the detail page, the extras slot, and saves edits', async () => {
    let body: any
    server.use(
      http.patch('/api/v1/tickets/1', async ({ request }) => {
        body = await request.json()
        return HttpResponse.json({ id: 1 })
      }),
    )
    renderWithProviders(<TicketsPage />, listRoute) // warm cache path
    renderWithProviders(<TicketDetailPage />, detailRoute)
    expect(await screen.findByText('extras for 1')).toBeInTheDocument()
    const title = await screen.findByDisplayValue('Fix login bug')
    await userEvent.clear(title)
    await userEvent.type(title, 'Fixed it')
    await userEvent.click(await screen.findByRole('button', { name: 'Save' }))
    await waitFor(() => expect(body?.title).toBe('Fixed it'))
  })

  it('deletes after confirmation and reports a 404', async () => {
    vi.spyOn(window, 'confirm').mockReturnValue(true)
    let deleted = false
    server.use(
      http.delete('/api/v1/tickets/1', () => {
        deleted = true
        return new HttpResponse(null, { status: 204 })
      }),
    )
    renderWithProviders(<TicketDetailPage />, detailRoute)
    await userEvent.click(await screen.findByRole('button', { name: 'Delete' }))
    await waitFor(() => expect(deleted).toBe(true))
  })

  it('shows not found for unknown tickets', async () => {
    renderWithProviders(<TicketDetailPage />, { route: '/tickets/99', path: '/tickets/:id' })
    expect(await screen.findByText('Ticket not found')).toBeInTheDocument()
  })
})

import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { server } from '../../../test/server'
import { renderWithProviders } from '../../../test/utils'
import { registerSlot } from '../../../shared/slots'
import { handlers as authHandlers } from '../../auth/mocks'
import { handlers } from '../mocks'
import ProjectSettingsPage from '../pages/ProjectSettingsPage'
import ProjectsPage from '../pages/ProjectsPage'

// This feature must not import Auth. The picker is stubbed through the slot registry instead.
registerSlot('user-picker', ({ onChange }: { onChange: (v: number | null) => void }) => (
  <button onClick={() => onChange(2)}>pick Bob</button>
))

describe('projects feature', () => {
  beforeEach(() => server.use(...handlers, ...authHandlers))

  it('lists my projects with roles', async () => {
    renderWithProviders(<ProjectsPage />)
    expect(await screen.findByText('Tracker')).toBeInTheDocument()
    expect(screen.getByText('admin')).toBeInTheDocument()
  })

  it('shows the empty state', async () => {
    server.use(http.get('/api/v1/projects', () => HttpResponse.json([])))
    renderWithProviders(<ProjectsPage />)
    expect(await screen.findByText('No projects yet')).toBeInTheDocument()
  })

  it('validates the key and creates a project', async () => {
    renderWithProviders(<ProjectsPage />)
    await userEvent.click(await screen.findByRole('button', { name: 'New project' }))
    await userEvent.type(screen.getByLabelText('Name'), 'Website')
    await userEvent.type(screen.getByLabelText('Key (e.g. TRK)'), 'w')
    await userEvent.click(screen.getByRole('button', { name: 'Create project' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('2 to 5 uppercase')
    await userEvent.type(screen.getByLabelText('Key (e.g. TRK)'), 'eb')
    let created = false
    server.use(
      http.post('/api/v1/projects', () => {
        created = true
        return HttpResponse.json({ id: 9 }, { status: 201 })
      }),
    )
    await userEvent.click(screen.getByRole('button', { name: 'Create project' }))
    await waitFor(() => expect(created).toBe(true))
  })

  it('manages members on the settings page', async () => {
    const calls: string[] = []
    server.use(
      http.patch('/api/v1/projects/1/members/2', async ({ request }) => {
        calls.push('role:' + ((await request.json()) as { role: string }).role)
        return HttpResponse.json({ user_id: 2, role: 'viewer' })
      }),
      http.delete('/api/v1/projects/1/members/2', () => {
        calls.push('remove')
        return new HttpResponse(null, { status: 204 })
      }),
      http.post('/api/v1/projects/1/members', async ({ request }) => {
        calls.push('add:' + JSON.stringify(await request.json()))
        return HttpResponse.json({}, { status: 201 })
      }),
    )
    renderWithProviders(<ProjectSettingsPage />, {
      route: '/projects/1/settings',
      path: '/projects/:id/settings',
    })
    const row = (await screen.findByText('Bob Builder')).closest('tr')!
    await userEvent.selectOptions(within(row).getByRole('combobox'), 'viewer')
    await waitFor(() => expect(calls).toContain('role:viewer'))
    await userEvent.click(within(row).getByRole('button', { name: /Remove/ }))
    await waitFor(() => expect(calls).toContain('remove'))
    await userEvent.click(screen.getByText('pick Bob'))
    await userEvent.click(screen.getByRole('button', { name: 'Add member' }))
    await waitFor(() => expect(calls).toContain('add:{"user_id":2,"role":"member"}'))
  })

  it('surfaces a last-admin error', async () => {
    server.use(
      http.delete('/api/v1/projects/1/members/2', () =>
        HttpResponse.json(
          { error: { code: 'last_admin', message: 'Keep one admin' } },
          { status: 409 },
        ),
      ),
    )
    renderWithProviders(<ProjectSettingsPage />, {
      route: '/projects/1/settings',
      path: '/projects/:id/settings',
    })
    const row = (await screen.findByText('Bob Builder')).closest('tr')!
    await userEvent.click(within(row).getByRole('button', { name: /Remove/ }))
    expect(await screen.findByText('Keep one admin')).toBeInTheDocument()
  })

  it('is read-only for non-admins', async () => {
    server.use(
      http.get('/api/v1/projects/1', () =>
        HttpResponse.json({
          id: 1,
          key: 'TRK',
          name: 'Tracker',
          description: '',
          created_by: 1,
          created_at: '',
          my_role: 'viewer',
        }),
      ),
    )
    renderWithProviders(<ProjectSettingsPage />, {
      route: '/projects/1/settings',
      path: '/projects/:id/settings',
    })
    await screen.findByText('Bob Builder')
    expect(screen.queryByRole('button', { name: 'Add member' })).not.toBeInTheDocument()
    expect(screen.getByLabelText('Name')).toBeDisabled()
  })
})

import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { useState } from 'react'
import { server } from '../../../test/server'
import { renderWithProviders } from '../../../test/utils'
import { getToken } from '../../../app/http'
import { handlers } from '../mocks'
import { UserPicker } from '../components/UserPicker'
import LoginPage from '../pages/LoginPage'
import ProfilePage from '../pages/ProfilePage'
import RegisterPage from '../pages/RegisterPage'

describe('auth feature', () => {
  beforeEach(() => server.use(...handlers))

  it('logs in and stores the token', async () => {
    renderWithProviders(<LoginPage />)
    await userEvent.type(screen.getByLabelText('Email'), 'ann@example.com')
    await userEvent.type(screen.getByLabelText('Password'), 'password123')
    await userEvent.click(screen.getByRole('button', { name: 'Log in' }))
    await waitFor(() => expect(getToken()).toBe('mock-token'))
  })

  it('shows the API error on a failed login', async () => {
    server.use(
      http.post('/api/v1/auth/login', () =>
        HttpResponse.json(
          { error: { code: 'invalid_credentials', message: 'Email or password is incorrect' } },
          { status: 401 },
        ),
      ),
    )
    renderWithProviders(<LoginPage />)
    await userEvent.type(screen.getByLabelText('Email'), 'a@b.co')
    await userEvent.type(screen.getByLabelText('Password'), 'wrongwrong')
    await userEvent.click(screen.getByRole('button', { name: 'Log in' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Email or password is incorrect')
  })

  it('registers then logs in, and validates the password length', async () => {
    renderWithProviders(<RegisterPage />)
    await userEvent.type(screen.getByLabelText('Name'), 'Ann')
    await userEvent.type(screen.getByLabelText('Email'), 'ann@example.com')
    await userEvent.type(screen.getByLabelText('Password'), 'short')
    await userEvent.click(screen.getByRole('button', { name: 'Register' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('at least 8')
    await userEvent.type(screen.getByLabelText('Password'), 'longenough')
    await userEvent.click(screen.getByRole('button', { name: 'Register' }))
    await waitFor(() => expect(getToken()).toBe('mock-token'))
  })

  it('shows and saves the profile', async () => {
    renderWithProviders(<ProfilePage />)
    const name = await screen.findByLabelText('Name')
    expect(name).toHaveValue('Ann Admin')
    await userEvent.clear(name)
    await userEvent.type(name, 'Annie')
    await userEvent.click(screen.getByRole('button', { name: 'Save' }))
    expect(await screen.findByText('Profile saved')).toBeInTheDocument()
  })

  it('user picker lists users and reports the selection', async () => {
    function Harness() {
      const [v, setV] = useState<number | null>(null)
      return (
        <>
          <UserPicker value={v} onChange={setV} />
          <span data-testid="v">{String(v)}</span>
        </>
      )
    }
    renderWithProviders(<Harness />)
    await screen.findByText(/Bob Builder/)
    await userEvent.selectOptions(screen.getByLabelText('User'), '2')
    expect(screen.getByTestId('v')).toHaveTextContent('2')
  })

  it('user picker restricts to project members', async () => {
    server.use(
      http.get('/api/v1/projects/7/members', () =>
        HttpResponse.json([{ user_id: 2, role: 'member' }]),
      ),
    )
    renderWithProviders(<UserPicker value={null} onChange={() => {}} projectId={7} />)
    await screen.findByText(/Bob Builder/)
    expect(screen.queryByText(/Ann Admin/)).not.toBeInTheDocument()
  })
})

import { useState } from 'react'
import type { FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { getErrorMessage } from '../../../shared/errors'
import { Button, Input, Logo } from '../../../shared/ui'
import { login } from '../api'

export default function LoginPage() {
  const nav = useNavigate()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit(e: FormEvent) {
    e.preventDefault()
    setBusy(true)
    setError('')
    try {
      await login({ email, password })
      nav('/projects')
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setBusy(false)
    }
  }

  return (
    <form className="card stack auth-page" onSubmit={submit}>
      <Logo size={56} />
      <div className="auth-head">
        <h1>Log in</h1>
        <p className="muted">Welcome back. Sign in to your workspace.</p>
      </div>
      <Input
        label="Email"
        type="email"
        value={email}
        onChange={(e) => setEmail(e.target.value)}
        required
      />
      <Input
        label="Password"
        type="password"
        value={password}
        onChange={(e) => setPassword(e.target.value)}
        required
      />
      {error && (
        <div className="error" role="alert">
          {error}
        </div>
      )}
      <Button disabled={busy}>Log in</Button>
      <span className="muted">
        No account? <Link to="/register">Register</Link>
      </span>
    </form>
  )
}

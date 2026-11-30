import { useState } from 'react'
import type { FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { getErrorMessage } from '../../../shared/errors'
import { Button, Input, Logo } from '../../../shared/ui'
import { login, register } from '../api'

export default function RegisterPage() {
  const nav = useNavigate()
  const [form, setForm] = useState({ name: '', email: '', password: '' })
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const set = (k: keyof typeof form) => (e: React.ChangeEvent<HTMLInputElement>) =>
    setForm({ ...form, [k]: e.target.value })

  async function submit(e: FormEvent) {
    e.preventDefault()
    if (form.password.length < 8) return setError('Password must be at least 8 characters')
    setBusy(true)
    setError('')
    try {
      await register(form)
      await login({ email: form.email, password: form.password })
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
        <h1>Create account</h1>
        <p className="muted">Start tracking your team's work in minutes.</p>
      </div>
      <Input label="Name" value={form.name} onChange={set('name')} required />
      <Input label="Email" type="email" value={form.email} onChange={set('email')} required />
      <Input
        label="Password"
        type="password"
        value={form.password}
        onChange={set('password')}
        required
      />
      {error && (
        <div className="error" role="alert">
          {error}
        </div>
      )}
      <Button disabled={busy}>Register</Button>
      <span className="muted">
        Have an account? <Link to="/login">Log in</Link>
      </span>
    </form>
  )
}

import { useQuery, useQueryClient } from '@tanstack/react-query'
import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { getErrorMessage } from '../../../shared/errors'
import { Button, Input, Spinner, useToast } from '../../../shared/ui'
import { getMe, updateMe } from '../api'

export default function ProfilePage() {
  const qc = useQueryClient()
  const { toast } = useToast()
  const { data: me, isLoading } = useQuery({ queryKey: ['me'], queryFn: getMe })
  const [name, setName] = useState('')
  const [oldPassword, setOld] = useState('')
  const [password, setNew] = useState('')

  useEffect(() => {
    if (me) setName(me.name)
  }, [me])

  async function save(e: FormEvent) {
    e.preventDefault()
    try {
      await updateMe({
        name,
        ...(password ? { password, old_password: oldPassword } : {}),
      })
      setOld('')
      setNew('')
      qc.invalidateQueries({ queryKey: ['me'] })
      toast('Profile saved')
    } catch (err) {
      toast(getErrorMessage(err), 'error')
    }
  }

  if (isLoading || !me) return <Spinner />
  return (
    <form className="card stack" style={{ maxWidth: 420 }} onSubmit={save}>
      <h1>Profile</h1>
      <div className="muted">{me.email}</div>
      <Input label="Name" value={name} onChange={(e) => setName(e.target.value)} required />
      <Input
        label="Current password"
        type="password"
        value={oldPassword}
        onChange={(e) => setOld(e.target.value)}
      />
      <Input
        label="New password"
        type="password"
        value={password}
        onChange={(e) => setNew(e.target.value)}
      />
      <Button>Save</Button>
    </form>
  )
}

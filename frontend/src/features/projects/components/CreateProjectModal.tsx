import { useState } from 'react'
import type { FormEvent } from 'react'
import { getErrorMessage } from '../../../shared/errors'
import { Button, Input, Modal, TextArea } from '../../../shared/ui'
import { createProject } from '../api'

export function CreateProjectModal({
  onClose,
  onCreated,
}: {
  onClose: () => void
  onCreated: (id: number) => void
}) {
  const [key, setKey] = useState('')
  const [name, setName] = useState('')
  const [description, setDescription] = useState('')
  const [error, setError] = useState('')

  async function submit(e: FormEvent) {
    e.preventDefault()
    if (!/^[A-Z]{2,5}$/.test(key)) return setError('Key must be 2 to 5 uppercase letters')
    try {
      const p = await createProject({ key, name, description })
      onCreated(p.id)
    } catch (err) {
      setError(getErrorMessage(err))
    }
  }

  return (
    <Modal title="New project" onClose={onClose}>
      <form className="stack" onSubmit={submit}>
        <Input label="Name" value={name} onChange={(e) => setName(e.target.value)} required />
        <Input
          label="Key (e.g. TRK)"
          value={key}
          onChange={(e) => setKey(e.target.value.toUpperCase())}
          maxLength={5}
          required
        />
        <TextArea
          label="Description"
          value={description}
          onChange={(e) => setDescription(e.target.value)}
        />
        {error && (
          <div className="error" role="alert">
            {error}
          </div>
        )}
        <Button>Create project</Button>
      </form>
    </Modal>
  )
}

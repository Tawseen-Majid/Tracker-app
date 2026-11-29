import { useState } from 'react'
import type { FormEvent } from 'react'
import { getErrorMessage } from '../../../shared/errors'
import { Slot } from '../../../shared/slots'
import type { Priority, TicketType } from '../../../shared/types'
import { Button, Input, Modal, Select, TextArea, useToast } from '../../../shared/ui'
import { assignTicket, createTicket } from '../api'

export function TicketFormModal({
  projectId,
  onClose,
  onCreated,
}: {
  projectId: number | string
  onClose: () => void
  onCreated: () => void
}) {
  const [title, setTitle] = useState('')
  const [description, setDescription] = useState('')
  const [type, setType] = useState<TicketType>('task')
  const [priority, setPriority] = useState<Priority>('medium')
  const [labels, setLabels] = useState('')
  const [due, setDue] = useState('')
  const [assignee, setAssignee] = useState<number | null>(null)
  const [error, setError] = useState('')
  const { toast } = useToast()

  async function submit(e: FormEvent) {
    e.preventDefault()
    let ticket
    try {
      ticket = await createTicket(projectId, {
        title,
        description,
        type,
        priority,
        labels: labels
          .split(',')
          .map((l) => l.trim())
          .filter(Boolean),
        due_date: due || null,
      })
    } catch (err) {
      setError(getErrorMessage(err))
      return
    }
    if (assignee !== null) {
      try {
        await assignTicket(ticket.id, assignee)
      } catch (err) {
        toast(`Ticket created, but it could not be assigned: ${getErrorMessage(err)}`, 'error')
      }
    }
    onCreated()
  }

  return (
    <Modal title="New ticket" onClose={onClose}>
      <form className="stack" onSubmit={submit}>
        <Input
          label="Title"
          value={title}
          maxLength={200}
          onChange={(e) => setTitle(e.target.value)}
          required
        />
        <TextArea
          label="Description"
          value={description}
          onChange={(e) => setDescription(e.target.value)}
        />
        <div className="row">
          <Select label="Type" value={type} onChange={(e) => setType(e.target.value as TicketType)}>
            <option>task</option>
            <option>bug</option>
            <option>story</option>
          </Select>
          <Select
            label="Priority"
            value={priority}
            onChange={(e) => setPriority(e.target.value as Priority)}
          >
            <option>low</option>
            <option>medium</option>
            <option>high</option>
            <option>urgent</option>
          </Select>
        </div>
        <Input
          label="Labels (comma separated)"
          value={labels}
          onChange={(e) => setLabels(e.target.value)}
        />
        <div className="row">
          <Input
            label="Due date"
            type="date"
            value={due}
            onChange={(e) => setDue(e.target.value)}
          />
          <div className="field">
            <label>Assignee</label>
            <Slot
              name="user-picker"
              projectId={projectId}
              value={assignee}
              label="Assignee"
              onChange={setAssignee}
            />
          </div>
        </div>
        {error && (
          <div className="error" role="alert">
            {error}
          </div>
        )}
        <Button>Create ticket</Button>
      </form>
    </Modal>
  )
}

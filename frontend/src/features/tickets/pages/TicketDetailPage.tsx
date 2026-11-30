import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { getErrorMessage } from '../../../shared/errors'
import { Slot } from '../../../shared/slots'
import { canEdit } from '../../../shared/types'
import type { Priority, TicketType } from '../../../shared/types'
import {
  Badge,
  Button,
  Input,
  Select,
  Spinner,
  TextArea,
  priorityTone,
  typeTone,
  useToast,
} from '../../../shared/ui'
import { useUsers } from '../../../shared/useUsers'
import { deleteTicket, getMe, getProject, getTicket, updateTicket } from '../api'

export default function TicketDetailPage() {
  const { id = '' } = useParams()
  const nav = useNavigate()
  const qc = useQueryClient()
  const { toast } = useToast()
  const ticket = useQuery({ queryKey: ['ticket', id], queryFn: () => getTicket(id) })
  const t = ticket.data
  const project = useQuery({
    queryKey: ['project', String(t?.project_id)],
    queryFn: () => getProject(t!.project_id),
    enabled: !!t,
  })
  const me = useQuery({ queryKey: ['me'], queryFn: getMe })
  const { nameOf } = useUsers([t?.reporter_id])
  const editable = canEdit(project.data?.my_role)
  const isAdmin = project.data?.my_role === 'admin'
  const [form, setForm] = useState({
    title: '',
    description: '',
    type: 'task' as TicketType,
    priority: 'medium' as Priority,
    labels: '',
    due_date: '',
  })

  useEffect(() => {
    if (t)
      setForm({
        title: t.title,
        description: t.description,
        type: t.type,
        priority: t.priority,
        labels: t.labels.join(', '),
        due_date: t.due_date ?? '',
      })
  }, [t])

  const save = useMutation({
    mutationFn: () =>
      updateTicket(id, {
        ...form,
        labels: form.labels
          .split(',')
          .map((l) => l.trim())
          .filter(Boolean),
        due_date: form.due_date || null,
      }),
    onSuccess: () => {
      toast('Ticket saved')
      qc.invalidateQueries({ queryKey: ['ticket', id] })
      qc.invalidateQueries({ queryKey: ['tickets'] })
    },
    onError: (e) => toast(getErrorMessage(e), 'error'),
  })
  const remove = useMutation({
    mutationFn: () => deleteTicket(id),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['tickets'] })
      nav(`/projects/${t!.project_id}/tickets`)
    },
    onError: (e) => toast(getErrorMessage(e), 'error'),
  })

  if (ticket.isError) return <div className="error">{getErrorMessage(ticket.error)}</div>
  if (!t) return <Spinner />
  const f =
    (k: keyof typeof form) =>
    (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement>) =>
      setForm({ ...form, [k]: e.target.value })

  return (
    <div className="stack">
      <Link to={`/projects/${t.project_id}/tickets`}>← Back to tickets</Link>
      <div className="page-head">
        <h1>
          #{t.number} {t.title}
        </h1>
        <div className="row">
          <Badge tone={typeTone[t.type]}>{t.type}</Badge>
          <Badge tone={priorityTone[t.priority]}>{t.priority}</Badge>
        </div>
      </div>
      <div className="ticket-layout">
        <div className="stack">
          <div className="card stack">
            <Input label="Title" value={form.title} disabled={!editable} onChange={f('title')} />
            <TextArea
              label="Description"
              value={form.description}
              disabled={!editable}
              onChange={f('description')}
            />
            <div className="row">
              <Select label="Type" value={form.type} disabled={!editable} onChange={f('type')}>
                <option>task</option>
                <option>bug</option>
                <option>story</option>
              </Select>
              <Select
                label="Priority"
                value={form.priority}
                disabled={!editable}
                onChange={f('priority')}
              >
                <option>low</option>
                <option>medium</option>
                <option>high</option>
                <option>urgent</option>
              </Select>
              <Input
                label="Due date"
                type="date"
                value={form.due_date}
                disabled={!editable}
                onChange={f('due_date')}
              />
            </div>
            <Input
              label="Labels (comma separated)"
              value={form.labels}
              disabled={!editable}
              onChange={f('labels')}
            />
            <div className="row">
              {editable && <Button onClick={() => save.mutate()}>Save</Button>}
              {(isAdmin || (editable && t.reporter_id === me.data?.id)) && (
                <Button
                  variant="danger"
                  onClick={() => window.confirm('Delete this ticket?') && remove.mutate()}
                >
                  Delete
                </Button>
              )}
            </div>
          </div>
          <Slot name="ticket-detail-extras" ticketId={t.id} projectId={t.project_id} />
        </div>
        <aside className="card prop-list">
          <h2>Details</h2>
          <div className="field">
            <label>Assignee</label>
            <Slot
              name="ticket-assignee-field"
              ticketId={t.id}
              projectId={t.project_id}
              disabled={!editable || t.reporter_id !== me.data?.id}
            />
            {t.reporter_id !== me.data?.id && (
              <span className="muted">Only the reporter can change the assignee</span>
            )}
          </div>
          <div className="field">
            <label>Reporter</label>
            <span>{nameOf(t.reporter_id)}</span>
          </div>
          <div className="field">
            <label>Created</label>
            <span>{new Date(t.created_at).toLocaleDateString()}</span>
          </div>
        </aside>
      </div>
    </div>
  )
}

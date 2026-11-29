import { keepPreviousData, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { canEdit } from '../../../shared/types'
import { Slot } from '../../../shared/slots'
import {
  Badge,
  Button,
  EmptyState,
  Input,
  Select,
  Spinner,
  priorityTone,
  typeTone,
} from '../../../shared/ui'
import { useUsers } from '../../../shared/useUsers'
import { getProject, listTickets } from '../api'
import type { TicketFilters } from '../api'
import { TicketFormModal } from '../components/TicketFormModal'

const PAGE_SIZE = 10

export default function TicketsPage() {
  const { id = '' } = useParams()
  const qc = useQueryClient()
  const [filters, setFilters] = useState<TicketFilters>({
    q: '',
    type: '',
    priority: '',
    label: '',
  })
  const [page, setPage] = useState(1)
  const [creating, setCreating] = useState(false)
  const project = useQuery({ queryKey: ['project', id], queryFn: () => getProject(id) })
  const tickets = useQuery({
    queryKey: ['tickets', id, filters, page],
    queryFn: () => listTickets(id, { ...filters, page, page_size: PAGE_SIZE }),
    placeholderData: keepPreviousData,
  })
  const { nameOf } = useUsers((tickets.data?.items ?? []).map((t) => t.reporter_id))
  const set = (patch: Partial<TicketFilters>) => {
    setFilters({ ...filters, ...patch })
    setPage(1)
  }
  const totalPages = Math.max(1, Math.ceil((tickets.data?.total ?? 0) / PAGE_SIZE))

  return (
    <div className="stack">
      <div className="page-head">
        <h1>Tickets</h1>
        {canEdit(project.data?.my_role) && (
          <Button onClick={() => setCreating(true)}>New ticket</Button>
        )}
      </div>
      <div className="row">
        <Input
          placeholder="Search…"
          aria-label="Search"
          value={filters.q}
          onChange={(e) => set({ q: e.target.value })}
        />
        <Select
          aria-label="Type filter"
          value={filters.type}
          onChange={(e) => set({ type: e.target.value as never })}
        >
          <option value="">All types</option>
          <option>bug</option>
          <option>task</option>
          <option>story</option>
        </Select>
        <Select
          aria-label="Priority filter"
          value={filters.priority}
          onChange={(e) => set({ priority: e.target.value as never })}
        >
          <option value="">All priorities</option>
          <option>low</option>
          <option>medium</option>
          <option>high</option>
          <option>urgent</option>
        </Select>
        <Input
          placeholder="Label"
          aria-label="Label filter"
          value={filters.label}
          onChange={(e) => set({ label: e.target.value })}
        />
      </div>
      {tickets.isLoading && <Spinner />}
      {tickets.data && tickets.data.items.length === 0 && (
        <EmptyState title="No tickets match">Try different filters or create a ticket.</EmptyState>
      )}
      {tickets.data && tickets.data.items.length > 0 && (
        <table>
          <thead>
            <tr>
              <th>#</th>
              <th>Title</th>
              <th>Type</th>
              <th>Priority</th>
              <th>Assignee</th>
              <th>Due</th>
              <th>Reporter</th>
            </tr>
          </thead>
          <tbody>
            {tickets.data.items.map((t) => (
              <tr key={t.id}>
                <td>{t.number}</td>
                <td>
                  <Link to={`/tickets/${t.id}`}>{t.title}</Link>{' '}
                  {t.labels.map((l) => (
                    <Badge key={l}>{l}</Badge>
                  ))}
                </td>
                <td>
                  <Badge tone={typeTone[t.type]}>{t.type}</Badge>
                </td>
                <td>
                  <Badge tone={priorityTone[t.priority]}>{t.priority}</Badge>
                </td>
                <td>
                  <Slot
                    name="ticket-assignee-badge"
                    ticketId={t.id}
                    projectId={t.project_id}
                    showName
                  />
                </td>
                <td>{t.due_date ?? <span className="muted">—</span>}</td>
                <td>{nameOf(t.reporter_id)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      <div className="row">
        <Button variant="secondary" disabled={page <= 1} onClick={() => setPage(page - 1)}>
          Previous
        </Button>
        <span>
          Page {page} of {totalPages}
        </span>
        <Button variant="secondary" disabled={page >= totalPages} onClick={() => setPage(page + 1)}>
          Next
        </Button>
      </div>
      {creating && (
        <TicketFormModal
          projectId={id}
          onClose={() => setCreating(false)}
          onCreated={() => {
            setCreating(false)
            qc.invalidateQueries({ queryKey: ['tickets', id] })
          }}
        />
      )}
    </div>
  )
}

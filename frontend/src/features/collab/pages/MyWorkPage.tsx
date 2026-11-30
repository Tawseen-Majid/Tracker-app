import { useQueries, useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { Badge, EmptyState, Select, Spinner, priorityTone, typeTone } from '../../../shared/ui'
import { getTicket, listProjects, myAssigned } from '../api'

export default function MyWorkPage() {
  const [status, setStatus] = useState('')
  const everything = useQuery({ queryKey: ['my-assigned', ''], queryFn: () => myAssigned() })
  const filtered = useQuery({
    queryKey: ['my-assigned', status],
    queryFn: () => myAssigned(status),
    enabled: status !== '',
  })
  const assigned = status ? filtered : everything
  const statuses = [
    ...new Set((everything.data ?? []).flatMap((a) => (a.status ? [a.status] : []))),
  ]
  const projects = useQuery({ queryKey: ['projects'], queryFn: listProjects })
  const tickets = useQueries({
    queries: (assigned.data ?? []).map((a) => ({
      queryKey: ['ticket', String(a.ticket_id)],
      queryFn: () => getTicket(a.ticket_id),
    })),
  })
  const statusOf = new Map((assigned.data ?? []).map((a) => [a.ticket_id, a.status]))

  if (assigned.isLoading) return <Spinner />
  const loaded = tickets.flatMap((t) => (t.data ? [t.data] : []))
  const byProject = new Map<number, typeof loaded>()
  for (const t of loaded) byProject.set(t.project_id, [...(byProject.get(t.project_id) ?? []), t])

  return (
    <div className="stack">
      <div className="page-head">
        <h1>My work</h1>
        {statuses.length > 0 && (
          <Select
            aria-label="Status filter"
            value={status}
            onChange={(e) => setStatus(e.target.value)}
          >
            <option value="">All statuses</option>
            {statuses.map((s) => (
              <option key={s}>{s}</option>
            ))}
          </Select>
        )}
      </div>
      {assigned.data?.length === 0 && (
        <EmptyState title="Nothing assigned to you">
          Tickets assigned to you will show up here.
        </EmptyState>
      )}
      {[...byProject.entries()].map(([pid, items]) => {
        const p = projects.data?.find((x) => x.id === pid)
        return (
          <section key={pid} className="card stack">
            <h2>{p ? `${p.key} · ${p.name}` : `Project ${pid}`}</h2>
            <ul className="timeline">
              {items.map((t) => (
                <li key={t.id} className="row">
                  <Link to={`/tickets/${t.id}`}>
                    #{t.number} {t.title}
                  </Link>
                  <Badge tone={priorityTone[t.priority]}>{t.priority}</Badge>
                  <Badge tone={typeTone[t.type]}>{t.type}</Badge>
                  {statusOf.get(t.id) && <span className="status-pill">{statusOf.get(t.id)}</span>}
                </li>
              ))}
            </ul>
          </section>
        )
      })}
    </div>
  )
}

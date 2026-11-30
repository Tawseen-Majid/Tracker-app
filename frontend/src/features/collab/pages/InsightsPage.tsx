import { useQuery } from '@tanstack/react-query'
import { useParams } from 'react-router-dom'
import { getErrorMessage } from '../../../shared/errors'
import { Spinner } from '../../../shared/ui'
import { useUsers } from '../../../shared/useUsers'
import { describe } from '../activityText'
import { projectActivity, projectStats } from '../api'

function Bars({ rows }: { rows: { label: string; count: number }[] }) {
  const max = Math.max(1, ...rows.map((r) => r.count))
  return (
    <div className="stack">
      {rows.map((r) => (
        <div key={r.label} className="row" style={{ flexWrap: 'nowrap' }}>
          <span style={{ width: 140 }}>{r.label}</span>
          <div style={{ flex: 1 }}>
            <div
              className="bar"
              style={{ width: `${(r.count / max) * 100}%` }}
              role="img"
              aria-label={`${r.label}: ${r.count}`}
            />
          </div>
          <span>{r.count}</span>
        </div>
      ))}
    </div>
  )
}

export default function InsightsPage() {
  const { id = '' } = useParams()
  const stats = useQuery({ queryKey: ['stats', id], queryFn: () => projectStats(id) })
  const activity = useQuery({
    queryKey: ['project-activity', id],
    queryFn: () => projectActivity(id),
  })
  const { nameOf } = useUsers([
    ...(stats.data?.per_assignee ?? []).map((a) => a.assignee_id),
    ...(activity.data?.items ?? []).flatMap((a) => [
      a.actor_id,
      a.payload.assignee_id,
      a.payload.user_id,
    ]),
  ])

  if (stats.isError) return <div className="error">{getErrorMessage(stats.error)}</div>
  if (!stats.data) return <Spinner />
  return (
    <div className="stack">
      <h1>Insights</h1>
      <div className="row">
        <section className="card stack" style={{ flex: 1, minWidth: 280 }}>
          <h2>Tickets per assignee</h2>
          <Bars
            rows={[
              ...stats.data.per_assignee.map((a) => ({
                label: nameOf(a.assignee_id),
                count: a.count,
              })),
              { label: 'Unassigned', count: stats.data.unassigned },
            ]}
          />
        </section>
        <section className="card stack" style={{ flex: 1, minWidth: 280 }}>
          <h2>Tickets per priority</h2>
          <Bars
            rows={stats.data.per_priority.map((p) => ({ label: p.priority, count: p.count }))}
          />
        </section>
      </div>
      <section className="card stack">
        <h2>Recent activity</h2>
        <ul className="timeline">
          {activity.data?.items.map((a) => (
            <li key={a.id}>{describe(a, nameOf)}</li>
          ))}
        </ul>
      </section>
    </div>
  )
}

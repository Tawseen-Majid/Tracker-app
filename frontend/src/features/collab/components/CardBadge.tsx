import { useQuery } from '@tanstack/react-query'
import { Avatar } from '../../../shared/ui'
import { useUsers } from '../../../shared/useUsers'
import { projectAssignees } from '../api'

/**
 * Registered in the slots board-card-badge and ticket-assignee-badge: shows who a ticket is
 * assigned to. One request per project (not per card); react-query shares it between all badges.
 */
export function CardBadge({
  ticketId,
  projectId,
  showName = false,
}: {
  ticketId: number
  projectId: number | string
  showName?: boolean
}) {
  const { data } = useQuery({
    queryKey: ['project-assignees', String(projectId)],
    queryFn: () => projectAssignees(projectId),
    staleTime: 15_000,
  })
  const assigneeId = data?.find((a) => a.ticket_id === ticketId)?.assignee_id ?? null
  const { nameOf } = useUsers([assigneeId])
  if (assigneeId === null) return showName ? <span className="muted">Unassigned</span> : null
  const name = nameOf(assigneeId)
  return (
    <span className="assignee">
      <Avatar name={name} size={showName ? 24 : 32} />
      {showName && <span>{name}</span>}
    </span>
  )
}

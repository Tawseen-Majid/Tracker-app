import { useDraggable } from '@dnd-kit/core'
import { Link } from 'react-router-dom'
import { Slot } from '../../../shared/slots'
import type { Ticket } from '../../../shared/types'
import { Badge, priorityTone, typeTone } from '../../../shared/ui'
import type { BoardColumn } from '../api'

const MAX_LABELS = 2

function dueInfo(due: string | null): { text: string; overdue: boolean } | null {
  if (!due) return null
  const d = new Date(`${due}T00:00:00`)
  const today = new Date()
  today.setHours(0, 0, 0, 0)
  return {
    text: d.toLocaleDateString(undefined, { month: 'short', day: 'numeric' }),
    overdue: d < today,
  }
}

/** The card's look, shared by the draggable card and the floating copy shown while dragging. */
export function CardFace({ ticket, children }: { ticket: Ticket; children?: React.ReactNode }) {
  const due = dueInfo(ticket.due_date)
  return (
    <>
      <div className="kcard-top">
        <Badge tone={typeTone[ticket.type]}>{ticket.type}</Badge>
        <Badge tone={priorityTone[ticket.priority]}>{ticket.priority}</Badge>
      </div>
      <Link
        className="kcard-title"
        to={`/tickets/${ticket.id}`}
        onPointerDown={(e) => e.stopPropagation()}
      >
        #{ticket.number} {ticket.title}
      </Link>
      <div className="kcard-meta">
        {ticket.labels.slice(0, MAX_LABELS).map((l) => (
          <Badge key={l}>{l}</Badge>
        ))}
        {ticket.labels.length > MAX_LABELS && <Badge>+{ticket.labels.length - MAX_LABELS}</Badge>}
      </div>
      <div className="kcard-foot">
        {due ? (
          <span className={`due ${due.overdue ? 'overdue' : ''}`} title="Due date">
            📅 {due.text}
          </span>
        ) : (
          <span />
        )}
        <Slot name="board-card-badge" ticketId={ticket.id} projectId={ticket.project_id} />
      </div>
      {children}
    </>
  )
}

export const cardStyle = (ticket: Ticket) =>
  ({ '--prio': `var(--prio-${ticket.priority})` }) as React.CSSProperties

export function KanbanCard({
  ticket,
  columns,
  currentColumn,
  canMove,
  onMove,
}: {
  ticket: Ticket
  columns: BoardColumn[]
  currentColumn: number
  canMove: boolean
  onMove: (columnId: number) => void
}) {
  const { attributes, listeners, setNodeRef, isDragging } = useDraggable({
    id: `card-${ticket.id}`,
    disabled: !canMove,
  })
  return (
    <div
      ref={setNodeRef}
      className={`kcard ${isDragging ? 'dragging' : ''}`}
      style={{ ...cardStyle(ticket), cursor: canMove ? undefined : 'default' }}
      {...attributes}
      {...listeners}
    >
      <CardFace ticket={ticket}>
        {canMove && (
          <select
            className="plain"
            aria-label={`Move #${ticket.number} to column`}
            value={currentColumn}
            onPointerDown={(e) => e.stopPropagation()}
            onKeyDown={(e) => e.stopPropagation()}
            onChange={(e) => onMove(Number(e.target.value))}
          >
            {columns.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name}
              </option>
            ))}
          </select>
        )}
      </CardFace>
    </div>
  )
}

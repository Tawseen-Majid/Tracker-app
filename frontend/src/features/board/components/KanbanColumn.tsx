import { useDroppable } from '@dnd-kit/core'
import { useState } from 'react'
import type { ReactNode } from 'react'
import { Button } from '../../../shared/ui'

export function KanbanColumn({
  id,
  name,
  accent,
  count,
  isAdmin,
  onRename,
  onDelete,
  children,
}: {
  id: number
  name: string
  accent: string
  count: number
  isAdmin: boolean
  onRename: (name: string) => void
  onDelete: () => void
  children: ReactNode
}) {
  const { setNodeRef, isOver } = useDroppable({ id: `col-${id}` })
  const [editing, setEditing] = useState(false)
  const [draft, setDraft] = useState(name)
  return (
    <section
      className={`column ${isOver ? 'over' : ''}`}
      ref={setNodeRef}
      style={{ '--col-accent': accent } as React.CSSProperties}
    >
      <h3 className="column-head">
        {editing ? (
          <form
            onSubmit={(e) => {
              e.preventDefault()
              if (draft.trim()) onRename(draft.trim())
              setEditing(false)
            }}
          >
            <input
              className="plain"
              aria-label="Column name"
              value={draft}
              onChange={(e) => setDraft(e.target.value)}
              autoFocus
            />
          </form>
        ) : (
          <span className="column-title">
            {name} <span className="count-pill">{count}</span>
          </span>
        )}
        {isAdmin && !editing && (
          <span className="column-actions">
            <Button variant="link" aria-label={`Rename ${name}`} onClick={() => setEditing(true)}>
              Rename
            </Button>
            <Button variant="link" aria-label={`Delete ${name}`} onClick={onDelete}>
              Delete
            </Button>
          </span>
        )}
      </h3>
      <div className="column-body">
        {count === 0 && <div className="column-empty">No tickets here yet</div>}
        {children}
      </div>
    </section>
  )
}

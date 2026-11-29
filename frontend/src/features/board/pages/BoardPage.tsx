import {
  DndContext,
  DragOverlay,
  PointerSensor,
  closestCorners,
  useSensor,
  useSensors,
} from '@dnd-kit/core'
import type { DragEndEvent, DragStartEvent } from '@dnd-kit/core'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { useEffect, useState } from 'react'
import { useParams } from 'react-router-dom'
import { getErrorMessage } from '../../../shared/errors'
import { canEdit } from '../../../shared/types'
import { Button, Input, Spinner, useToast } from '../../../shared/ui'
import {
  addColumn,
  deleteColumn,
  getBoard,
  getProject,
  getTicketsByIds,
  moveCard,
  renameColumn,
} from '../api'
import type { BoardColumn } from '../api'
import { CardFace, KanbanCard, cardStyle } from '../components/KanbanCard'
import { KanbanColumn } from '../components/KanbanColumn'
import { applyMove, findCard, resolveDrop } from '../moves'

const ACCENTS = ['#7b859c', '#7c9bff', '#f59f00', '#12b886', '#be4bdb', '#fa5252']

export default function BoardPage() {
  const { id = '' } = useParams()
  const qc = useQueryClient()
  const { toast } = useToast()
  const [columns, setColumns] = useState<BoardColumn[]>([])
  const [newName, setNewName] = useState('')
  const [dragging, setDragging] = useState<number | null>(null)
  const sensors = useSensors(useSensor(PointerSensor, { activationConstraint: { distance: 6 } }))

  const project = useQuery({ queryKey: ['project', id], queryFn: () => getProject(id) })
  const board = useQuery({ queryKey: ['board', id], queryFn: () => getBoard(id) })
  const ids = (board.data?.columns ?? []).flatMap((c) => c.cards.map((x) => x.ticket_id))
  const tickets = useQuery({
    queryKey: ['board-tickets', id, ids.join(',')],
    queryFn: () => getTicketsByIds(id, ids),
    enabled: !!board.data,
  })
  useEffect(() => {
    if (board.data) setColumns(board.data.columns)
  }, [board.data])

  const ticketById = new Map((tickets.data ?? []).map((t) => [t.id, t]))
  const mayMove = canEdit(project.data?.my_role)
  const isAdmin = project.data?.my_role === 'admin'

  /** Optimistic move: update the UI first, roll back and toast if the API refuses. */
  async function move(ticketId: number, columnId: number, position: number) {
    const before = columns
    const target = before.find((c) => c.id === columnId)
    if (!target) return
    const others = target.cards.filter((c) => c.ticket_id !== ticketId).length
    position = Math.min(position, others)
    const current = findCard(before, ticketId)
    if (current && current.columnId === columnId && current.position === position) return
    setColumns(applyMove(before, ticketId, columnId, position))
    try {
      await moveCard(ticketId, columnId, position)
      qc.invalidateQueries({ queryKey: ['board', id] })
    } catch (e) {
      setColumns(before)
      toast(getErrorMessage(e), 'error')
    }
  }

  function onDragStart(e: DragStartEvent) {
    setDragging(Number(String(e.active.id).slice(5)))
  }

  function onDragEnd(e: DragEndEvent) {
    setDragging(null)
    if (!e.over || !mayMove) return
    const ticketId = Number(String(e.active.id).slice(5))
    const drop = resolveDrop(columns, String(e.over.id))
    if (drop) move(ticketId, drop.columnId, drop.position)
  }

  async function admin(fn: () => Promise<unknown>) {
    try {
      await fn()
      qc.invalidateQueries({ queryKey: ['board', id] })
    } catch (e) {
      toast(getErrorMessage(e), 'error')
    }
  }

  if (board.isLoading) return <Spinner />
  if (board.isError) return <div className="error">{getErrorMessage(board.error)}</div>

  return (
    <div className="stack">
      <h1>Board</h1>
      <DndContext
        sensors={sensors}
        collisionDetection={closestCorners}
        onDragStart={onDragStart}
        onDragEnd={onDragEnd}
        onDragCancel={() => setDragging(null)}
      >
        <div className="board">
          {columns.map((col, i) => (
            <KanbanColumn
              key={col.id}
              id={col.id}
              name={col.name}
              accent={ACCENTS[i % ACCENTS.length]!}
              count={col.cards.length}
              isAdmin={isAdmin}
              onRename={(name) => admin(() => renameColumn(id, col.id, name))}
              onDelete={() => admin(() => deleteColumn(id, col.id))}
            >
              {col.cards.map((c) => {
                const t = ticketById.get(c.ticket_id)
                return t ? (
                  <KanbanCard
                    key={t.id}
                    ticket={t}
                    columns={columns}
                    currentColumn={col.id}
                    canMove={mayMove}
                    onMove={(columnId) => move(t.id, columnId, 9999)}
                  />
                ) : null
              })}
            </KanbanColumn>
          ))}
        </div>
        <DragOverlay>
          {dragging !== null && ticketById.get(dragging) ? (
            <div className="kcard overlay" style={cardStyle(ticketById.get(dragging)!)}>
              <CardFace ticket={ticketById.get(dragging)!} />
            </div>
          ) : null}
        </DragOverlay>
      </DndContext>
      {isAdmin && (
        <form
          className="row"
          onSubmit={(e) => {
            e.preventDefault()
            if (newName.trim())
              admin(() => addColumn(id, newName.trim())).then(() => setNewName(''))
          }}
        >
          <Input
            aria-label="New column name"
            placeholder="New column"
            value={newName}
            onChange={(e) => setNewName(e.target.value)}
          />
          <Button>Add column</Button>
        </form>
      )}
    </div>
  )
}

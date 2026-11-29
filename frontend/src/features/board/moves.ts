import type { BoardColumn } from './api'

/** Pure helper: moves a card and renumbers positions, mirroring what the backend does. */
export function applyMove(
  columns: BoardColumn[],
  ticketId: number,
  toColumnId: number,
  toPosition: number,
): BoardColumn[] {
  const next = columns.map((c) => ({
    ...c,
    cards: c.cards.filter((x) => x.ticket_id !== ticketId),
  }))
  const target = next.find((c) => c.id === toColumnId)
  if (!target) return columns
  const pos = Math.max(0, Math.min(toPosition, target.cards.length))
  target.cards.splice(pos, 0, { ticket_id: ticketId, position: pos })
  return next.map((c) => ({ ...c, cards: c.cards.map((x, i) => ({ ...x, position: i })) }))
}

/** Works out the drop target from dnd-kit ids: "col-<id>" or "card-<ticketId>". */
export function resolveDrop(
  columns: BoardColumn[],
  overId: string,
): { columnId: number; position: number } | null {
  if (overId.startsWith('col-')) {
    const col = columns.find((c) => c.id === Number(overId.slice(4)))
    return col ? { columnId: col.id, position: col.cards.length } : null
  }
  if (overId.startsWith('card-')) {
    const tid = Number(overId.slice(5))
    for (const c of columns) {
      const idx = c.cards.findIndex((x) => x.ticket_id === tid)
      if (idx >= 0) return { columnId: c.id, position: idx }
    }
  }
  return null
}

export const findCard = (columns: BoardColumn[], ticketId: number) => {
  for (const c of columns) {
    const idx = c.cards.findIndex((x) => x.ticket_id === ticketId)
    if (idx >= 0) return { columnId: c.id, position: idx }
  }
  return null
}

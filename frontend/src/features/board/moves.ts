import type { BoardColumn } from './api'

// TODO(Part 4, Member 4): pure drag-and-drop helpers; the original design had applyMove,
// resolveDrop and findCard. Tests for these need no network.
export function applyMove(
  columns: BoardColumn[],
  _ticketId: number,
  _toColumnId: number,
  _toPosition: number,
): BoardColumn[] {
  return columns
}

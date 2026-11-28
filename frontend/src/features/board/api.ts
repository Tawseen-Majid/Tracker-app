// TODO(Part 4, Member 4): typed axios wrappers (import { http } from '../../app/http').
// The original design exposed: getBoard, getTicketsByIds, moveCard, addColumn, renameColumn,
// deleteColumn, getProject.
export type BoardCard = { ticket_id: number; position: number }
export type BoardColumn = { id: number; name: string; position: number; cards: BoardCard[] }
export type Board = { columns: BoardColumn[] }

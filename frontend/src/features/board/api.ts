import { http } from '../../app/http'
import type { Page, Project, Ticket } from '../../shared/types'

export type BoardCard = { ticket_id: number; position: number }
export type BoardColumn = { id: number; name: string; position: number; cards: BoardCard[] }
export type Board = { columns: BoardColumn[] }

export const getBoard = async (pid: number | string) =>
  (await http.get<Board>(`/projects/${pid}/board`)).data
export const getTicketsByIds = async (pid: number | string, ids: number[]) =>
  ids.length
    ? (
        await http.get<Page<Ticket>>(`/projects/${pid}/tickets`, {
          params: { ids: ids.join(','), page_size: 100 },
        })
      ).data.items
    : []
export const moveCard = async (ticketId: number, column_id: number, position: number) =>
  (await http.patch(`/cards/${ticketId}`, { column_id, position })).data
export const addColumn = async (pid: number | string, name: string) =>
  (await http.post(`/projects/${pid}/columns`, { name })).data
export const renameColumn = async (pid: number | string, id: number, name: string) =>
  (await http.patch(`/projects/${pid}/columns/${id}`, { name })).data
export const deleteColumn = async (pid: number | string, id: number) => {
  await http.delete(`/projects/${pid}/columns/${id}`)
}
export const getProject = async (id: number | string) =>
  (await http.get<Project>(`/projects/${id}`)).data

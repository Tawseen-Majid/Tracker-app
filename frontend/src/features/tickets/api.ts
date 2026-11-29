import { http } from '../../app/http'
import type { Page, Priority, Project, Ticket, TicketType } from '../../shared/types'

export type TicketFilters = {
  q?: string
  type?: TicketType | ''
  priority?: Priority | ''
  label?: string
  reporter_id?: number | ''
  page?: number
  page_size?: number
}
export type TicketInput = {
  title: string
  description: string
  type: TicketType
  priority: Priority
  labels: string[]
  due_date: string | null
}

const clean = (f: TicketFilters) =>
  Object.fromEntries(Object.entries(f).filter(([, v]) => v !== '' && v !== undefined))

export const listTickets = async (projectId: number | string, f: TicketFilters) =>
  (await http.get<Page<Ticket>>(`/projects/${projectId}/tickets`, { params: clean(f) })).data
export const createTicket = async (projectId: number | string, b: TicketInput) =>
  (await http.post<Ticket>(`/projects/${projectId}/tickets`, b)).data
export const getTicket = async (id: number | string) =>
  (await http.get<Ticket>(`/tickets/${id}`)).data
export const updateTicket = async (id: number | string, b: Partial<TicketInput>) =>
  (await http.patch<Ticket>(`/tickets/${id}`, b)).data
export const deleteTicket = async (id: number | string) => {
  await http.delete(`/tickets/${id}`)
}
export const getProject = async (id: number | string) =>
  (await http.get<Project>(`/projects/${id}`)).data
export const getMe = async () => (await http.get<{ id: number }>('/users/me')).data
/** Assignments belong to Collaboration; Tickets only uses its public HTTP endpoint. */
export const assignTicket = async (id: number, userId: number | null) =>
  (await http.put(`/tickets/${id}/assignee`, { user_id: userId })).data

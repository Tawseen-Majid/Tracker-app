import { http } from '../../app/http'
import type { Page, Project, Role, Ticket, User } from '../../shared/types'

export type Comment = {
  id: number
  ticket_id: number
  author_id: number
  body: string
  created_at: string
  edited_at: string | null
}
export type Activity = {
  id: number
  project_id: number
  ticket_id: number | null
  actor_id: number
  action: string
  payload: Record<string, any>
  created_at: string
}
export type Stats = {
  total: number
  unassigned: number
  per_assignee: { assignee_id: number | null; count: number }[]
  per_priority: { priority: string; count: number }[]
}

export const getAssignee = async (tid: number) =>
  (await http.get<{ assignee_id: number | null }>(`/tickets/${tid}/assignee`)).data
export const setAssignee = async (tid: number, user_id: number | null) =>
  (await http.put<{ assignee_id: number | null }>(`/tickets/${tid}/assignee`, { user_id })).data
export const listComments = async (tid: number) =>
  (await http.get<Comment[]>(`/tickets/${tid}/comments`)).data
export const addComment = async (tid: number, body: string) =>
  (await http.post<Comment>(`/tickets/${tid}/comments`, { body })).data
export const editComment = async (id: number, body: string) =>
  (await http.patch<Comment>(`/comments/${id}`, { body })).data
export const deleteComment = async (id: number) => {
  await http.delete(`/comments/${id}`)
}
export const ticketActivity = async (tid: number) =>
  (await http.get<Activity[]>(`/tickets/${tid}/activity`)).data
export const projectActivity = async (pid: number | string) =>
  (await http.get<Page<Activity>>(`/projects/${pid}/activity`, { params: { page_size: 20 } })).data
export type AssignedItem = { ticket_id: number; project_id: number; status: string | null }
export const myAssigned = async (status = '') =>
  (await http.get<AssignedItem[]>('/me/assigned', { params: status ? { status } : {} })).data
/** One request for every assigned ticket of a project (board cards and ticket rows use it). */
export const projectAssignees = async (pid: number | string) =>
  (await http.get<{ ticket_id: number; assignee_id: number }[]>(`/projects/${pid}/assignees`)).data
export const projectStats = async (pid: number | string) =>
  (await http.get<Stats>(`/projects/${pid}/stats`)).data
export const getTicket = async (id: number) => (await http.get<Ticket>(`/tickets/${id}`)).data
export const listProjects = async () => (await http.get<Project[]>('/projects')).data
export const getProject = async (id: number | string) =>
  (await http.get<Project>(`/projects/${id}`)).data
export const getMe = async () => (await http.get<User>('/users/me')).data
export type { Role }

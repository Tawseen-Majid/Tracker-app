import { http } from '../../app/http'
import type { Project, Role } from '../../shared/types'

export type Member = { user_id: number; role: Role }

export const listProjects = async () => (await http.get<Project[]>('/projects')).data
export const getProject = async (id: number | string) =>
  (await http.get<Project>(`/projects/${id}`)).data
export const createProject = async (b: { key: string; name: string; description: string }) =>
  (await http.post<Project>('/projects', b)).data
export const updateProject = async (
  id: number | string,
  b: Partial<Pick<Project, 'name' | 'description'>>,
) => (await http.patch<Project>(`/projects/${id}`, b)).data
export const deleteProject = async (id: number | string) => {
  await http.delete(`/projects/${id}`)
}
export const listMembers = async (id: number | string) =>
  (await http.get<Member[]>(`/projects/${id}/members`)).data
export const addMember = async (id: number | string, user_id: number, role: Role) =>
  (await http.post<Member>(`/projects/${id}/members`, { user_id, role })).data
export const changeRole = async (id: number | string, userId: number, role: Role) =>
  (await http.patch<Member>(`/projects/${id}/members/${userId}`, { role })).data
export const removeMember = async (id: number | string, userId: number) => {
  await http.delete(`/projects/${id}/members/${userId}`)
}

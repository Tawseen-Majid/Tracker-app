// Shapes agreed in contracts/openapi.yaml. Frozen: shared by all features.
export type Role = 'viewer' | 'member' | 'admin'
export type User = { id: number; email: string; name: string }
export type Project = {
  id: number
  key: string
  name: string
  description: string
  created_by: number
  created_at: string
  my_role: Role
}
export type TicketType = 'bug' | 'task' | 'story'
export type Priority = 'low' | 'medium' | 'high' | 'urgent'
export type Ticket = {
  id: number
  project_id: number
  number: number
  title: string
  description: string
  type: TicketType
  priority: Priority
  labels: string[]
  due_date: string | null
  reporter_id: number
  created_at: string
  updated_at: string
}
export type Page<T> = { items: T[]; total: number; page: number; page_size: number }
export const canEdit = (role?: Role) => role === 'member' || role === 'admin'

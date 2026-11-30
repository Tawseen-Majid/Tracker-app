import type { Activity } from './api'

/** Human-readable one-liner for an activity row. */
export function describe(a: Activity, nameOf: (id: number) => string): string {
  const who = nameOf(a.actor_id)
  const p = a.payload
  switch (a.action) {
    case 'ticket.created':
      return `${who} created the ticket "${p.title}"`
    case 'ticket.updated':
      return `${who} changed ${Object.keys(p.changes ?? {}).join(', ') || 'the ticket'}`
    case 'ticket.moved':
      return `${who} moved the ticket to another column`
    case 'ticket.deleted':
      return `${who} deleted the ticket "${p.title}"`
    case 'ticket.assigned':
      return p.assignee_id
        ? `${who} assigned it to ${nameOf(p.assignee_id)}`
        : `${who} unassigned it`
    case 'comment.added':
      return `${who} commented`
    case 'project.member_added':
      return `${who} added ${nameOf(p.user_id)} as ${p.role}`
    case 'project.created':
      return `${who} created the project`
    default:
      return `${who} ${a.action}`
  }
}

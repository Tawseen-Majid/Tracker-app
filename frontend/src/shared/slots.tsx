import type { ComponentType } from 'react'

// Features never import each other. They meet through named slots.
//  ticket-detail-extras {ticketId, projectId}  rendered by Tickets, filled by Collaboration
//  user-picker          {value, onChange, projectId?}  registered by Auth, used by others
//  board-card-badge     {ticketId}  rendered by Board, filled by Collaboration
const registry: Record<string, ComponentType<any>> = {}

export const registerSlot = (name: string, c: ComponentType<any>) => {
  registry[name] = c
}

export function Slot({ name, ...props }: { name: string; [k: string]: any }) {
  const C = registry[name]
  return C ? <C {...props} /> : null
}

import type { RouteObject } from 'react-router-dom'

export type NavItem = { label: string; to: string; order: number }
export type ProjectNavItem = { label: string; to: (projectId: string) => string; order: number }
export type Feature = {
  routes: RouteObject[]
  nav?: NavItem[]
  /** Tabs shown only inside a project page (/projects/:id/...) */
  projectNav?: ProjectNavItem[]
}

// Auto-discovery: every features/*/routes.tsx default-exports a Feature.
const mods = import.meta.glob('../features/*/routes.tsx', { eager: true }) as Record<
  string,
  { default: Feature }
>

export const features = Object.values(mods).map((m) => m.default)
export const allRoutes = features.flatMap((f) => f.routes)
export const navItems = features.flatMap((f) => f.nav ?? []).sort((a, b) => a.order - b.order)
export const projectNavItems = features
  .flatMap((f) => f.projectNav ?? [])
  .sort((a, b) => a.order - b.order)

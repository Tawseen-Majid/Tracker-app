import { useQuery } from '@tanstack/react-query'
import { NavLink, Navigate, Outlet, useLocation } from 'react-router-dom'
import { LogoMark } from '../shared/ui/Logo'
import { Spinner } from '../shared/ui/Spinner'
import type { Project } from '../shared/types'
import { navItems, projectNavItems } from './features'
import { clearToken, getToken, http } from './http'

export const PUBLIC_PATHS = ['/login', '/register']

function ProjectTabs({ projectId }: { projectId: string }) {
  const { data } = useQuery({
    queryKey: ['layout-project', projectId],
    queryFn: async () => (await http.get<Project>(`/projects/${projectId}`)).data,
  })
  return (
    <div className="project-bar">
      <h2>{data ? `${data.key} · ${data.name}` : <Spinner />}</h2>
      <nav className="tabs">
        {projectNavItems.map((i) => (
          <NavLink key={i.label} to={i.to(projectId)}>
            {i.label}
          </NavLink>
        ))}
      </nav>
    </div>
  )
}

export function Layout() {
  const { pathname } = useLocation()
  const isPublic = PUBLIC_PATHS.includes(pathname)
  if (!isPublic && !getToken()) return <Navigate to="/login" replace />
  if (isPublic) return <Outlet />

  const match = pathname.match(/^\/projects\/(\d+)(\/|$)/)
  return (
    <div className="shell">
      <aside className="sidebar">
        <div className="brand">
          <LogoMark size={28} />
          <span>Tracker</span>
        </div>
        <nav>
          {navItems.map((i) => (
            <NavLink key={i.to} to={i.to}>
              {i.label}
            </NavLink>
          ))}
        </nav>
        <button
          className="link"
          onClick={() => {
            clearToken()
            location.href = '/login'
          }}
        >
          Log out
        </button>
      </aside>
      <main className="content">
        {match && <ProjectTabs projectId={match[1]} />}
        <Outlet />
      </main>
    </div>
  )
}

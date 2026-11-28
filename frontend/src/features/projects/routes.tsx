import type { Feature } from '../../app/features'
import ProjectSettingsPage from './pages/ProjectSettingsPage'
import ProjectsPage from './pages/ProjectsPage'

const feature: Feature = {
  routes: [
    { path: '/projects', element: <ProjectsPage /> },
    { path: '/projects/:id/settings', element: <ProjectSettingsPage /> },
  ],
  nav: [{ label: 'Projects', to: '/projects', order: 10 }],
  projectNav: [{ label: 'Settings', to: (id) => `/projects/${id}/settings`, order: 90 }],
}
export default feature

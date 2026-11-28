import type { Feature } from '../../app/features'
import BoardPage from './pages/BoardPage'

const feature: Feature = {
  routes: [{ path: '/projects/:id/board', element: <BoardPage /> }],
  projectNav: [{ label: 'Board', to: (id) => `/projects/${id}/board`, order: 20 }],
}
export default feature

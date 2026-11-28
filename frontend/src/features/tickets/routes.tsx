import type { Feature } from '../../app/features'
import TicketDetailPage from './pages/TicketDetailPage'
import TicketsPage from './pages/TicketsPage'

const feature: Feature = {
  routes: [
    { path: '/projects/:id/tickets', element: <TicketsPage /> },
    { path: '/tickets/:id', element: <TicketDetailPage /> },
  ],
  projectNav: [{ label: 'Tickets', to: (id) => `/projects/${id}/tickets`, order: 10 }],
}
export default feature

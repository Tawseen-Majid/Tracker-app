import type { Feature } from '../../app/features'
import { registerSlot } from '../../shared/slots'
import { AssigneeField } from './components/AssigneeField'
import { CardBadge } from './components/CardBadge'
import { TicketExtras } from './components/TicketExtras'
import InsightsPage from './pages/InsightsPage'
import MyWorkPage from './pages/MyWorkPage'

registerSlot('ticket-detail-extras', TicketExtras)
registerSlot('board-card-badge', CardBadge)
registerSlot('ticket-assignee-badge', CardBadge)
registerSlot('ticket-assignee-field', AssigneeField)

const feature: Feature = {
  routes: [
    { path: '/my-work', element: <MyWorkPage /> },
    { path: '/projects/:id/insights', element: <InsightsPage /> },
  ],
  nav: [{ label: 'My work', to: '/my-work', order: 5 }],
  projectNav: [{ label: 'Insights', to: (id) => `/projects/${id}/insights`, order: 30 }],
}
export default feature

import type { Feature } from '../../app/features'
import { registerSlot } from '../../shared/slots'
import { UserPicker } from './components/UserPicker'
import LoginPage from './pages/LoginPage'
import ProfilePage from './pages/ProfilePage'
import RegisterPage from './pages/RegisterPage'

registerSlot('user-picker', UserPicker)

const feature: Feature = {
  routes: [
    { path: '/login', element: <LoginPage /> },
    { path: '/register', element: <RegisterPage /> },
    { path: '/profile', element: <ProfilePage /> },
  ],
  nav: [{ label: 'Profile', to: '/profile', order: 90 }],
}
export default feature

import { RouterProvider, createBrowserRouter, Navigate } from 'react-router-dom'
import { Layout } from './app/Layout'
import { allRoutes } from './app/features'

export const routes = [
  {
    element: <Layout />,
    children: [{ path: '/', element: <Navigate to="/projects" replace /> }, ...allRoutes],
  },
]

export default function App() {
  return <RouterProvider router={createBrowserRouter(routes)} />
}

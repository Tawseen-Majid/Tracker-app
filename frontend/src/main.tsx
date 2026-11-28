import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import React from 'react'
import ReactDOM from 'react-dom/client'
import App from './App'
import './shared/styles.css'
import { ToastProvider } from './shared/ui/Toast'

async function bootstrap() {
  if (import.meta.env.VITE_MOCK === '1') {
    const { startMocks } = await import('./app/mocks')
    await startMocks()
  }
  const client = new QueryClient({ defaultOptions: { queries: { retry: 1, staleTime: 10_000 } } })
  ReactDOM.createRoot(document.getElementById('root')!).render(
    <React.StrictMode>
      <QueryClientProvider client={client}>
        <ToastProvider>
          <App />
        </ToastProvider>
      </QueryClientProvider>
    </React.StrictMode>,
  )
}
bootstrap()

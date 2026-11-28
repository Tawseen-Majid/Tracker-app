import { setupServer } from 'msw/node'

// Tests start with no handlers; each test registers what it needs with server.use(...),
// usually by reusing a feature's own mock handlers (see features/*/mocks.ts).
export const server = setupServer()

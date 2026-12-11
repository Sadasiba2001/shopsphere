import { render } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'

import { AppRoutes } from '../app/routes/AppRoutes'
import { AuthProvider } from '../context/AuthContext'
import { saveTokens } from '../services/api'
import type { Role, User } from '../types'

export function userWithRole(role: Role, overrides: Partial<User> = {}): User {
  return {
    id: 1,
    email: `${role.toLowerCase()}@example.com`,
    first_name: 'Test',
    last_name: 'User',
    phone: '9876543210',
    role,
    date_joined: '2026-01-01T00:00:00Z',
    ...overrides,
  }
}

export function signIn() {
  saveTokens({ access: 'access-token', refresh: 'refresh-token' })
}

export function renderApp(path: string) {
  const user = userEvent.setup()
  const view = render(
    <MemoryRouter initialEntries={[path]}>
      <AuthProvider>
        <AppRoutes />
      </AuthProvider>
    </MemoryRouter>,
  )
  return { user, ...view }
}

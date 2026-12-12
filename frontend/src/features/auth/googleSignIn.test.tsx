import { act, screen, waitFor, within } from '@testing-library/react'
import { beforeEach, expect, it, vi } from 'vitest'

import type { GoogleCredentialResponse, GoogleIdentityApi } from '../../services/googleIdentity'
import { mockApi } from '../../test/mockApi'
import { renderApp, signIn, userWithRole } from '../../test/renderApp'

const ID_TOKEN = 'google-id-token'

let sendCredential: ((response: GoogleCredentialResponse) => void) | undefined

function stubGoogle() {
  const api: GoogleIdentityApi = {
    initialize: vi.fn((options) => {
      sendCredential = options.callback
    }),
    renderButton: vi.fn(),
  }
  vi.stubGlobal('google', { accounts: { id: api } })
  return api
}

async function chooseGoogleAccount() {
  await waitFor(() => expect(sendCredential).toBeDefined())
  await act(async () => sendCredential?.({ credential: ID_TOKEN }))
}

beforeEach(() => {
  sendCredential = undefined
  vi.stubEnv('VITE_GOOGLE_CLIENT_ID', 'test-client.apps.googleusercontent.com')
  return () => vi.unstubAllEnvs()
})

it('signs in with the Google ID token and stores the session', async () => {
  const google = stubGoogle()
  const api = mockApi({
    'POST /users/login/google/': {
      message: 'Login successful.',
      data: { user: userWithRole('CUSTOMER'), tokens: { access: 'new-access', refresh: 'new-refresh' }, created: false },
    },
  })
  renderApp('/login')

  await chooseGoogleAccount()

  await waitFor(() => expect(localStorage.getItem('shopsphere.accessToken')).toBe('new-access'))
  expect(api.sent('POST', '/users/login/google/')[0].body).toEqual({ id_token: ID_TOKEN })
  expect(google.initialize).toHaveBeenCalledWith(
    expect.objectContaining({ client_id: 'test-client.apps.googleusercontent.com' }),
  )
})

it('shows why Google sign-in was refused', async () => {
  stubGoogle()
  mockApi({
    'POST /users/login/google/': {
      status: 409,
      message: 'An account with this email already exists. Sign in with your password, then connect Google from your account settings.',
    },
  })
  renderApp('/login')

  await chooseGoogleAccount()

  expect(await screen.findByText(/Sign in with your password, then connect Google/)).toBeInTheDocument()
  expect(localStorage.getItem('shopsphere.accessToken')).toBeNull()
})

it('hides Google sign-in when no client ID is configured', async () => {
  vi.stubEnv('VITE_GOOGLE_CLIENT_ID', '')
  stubGoogle()
  mockApi({})
  renderApp('/login')

  expect(await screen.findByRole('button', { name: 'Sign in' })).toBeInTheDocument()
  expect(screen.queryByTestId('google-sign-in')).not.toBeInTheDocument()
})

it('connects Google from the profile after confirming the password', async () => {
  signIn()
  stubGoogle()
  const api = mockApi({
    'GET /users/me/': { data: { user: userWithRole('SELLER') } },
    'GET /users/me/google/': { data: { google: { connected: false } } },
    'POST /users/me/google/': { message: 'Google account connected.', data: { google: { connected: true } } },
  })
  const { user } = renderApp('/seller/profile')

  const section = (await screen.findByText('Google sign-in')).closest('section') as HTMLElement
  await user.type(within(section).getByLabelText(/^Current password/), 'my-password-1')
  await chooseGoogleAccount()

  expect(await screen.findByText('Google account connected.')).toBeInTheDocument()
  expect(screen.getByText('Connected')).toBeInTheDocument()
  expect(api.sent('POST', '/users/me/google/')[0].body).toEqual({ id_token: ID_TOKEN, password: 'my-password-1' })
})

it('asks for the password before connecting Google', async () => {
  signIn()
  stubGoogle()
  const api = mockApi({
    'GET /users/me/': { data: { user: userWithRole('CUSTOMER') } },
    'GET /users/me/google/': { data: { google: { connected: false } } },
  })
  renderApp('/my-profile')

  await screen.findByText('Google sign-in')
  await chooseGoogleAccount()

  expect(await screen.findByText(/Enter your current password before choosing/)).toBeInTheDocument()
  expect(api.sent('POST', '/users/me/google/')).toHaveLength(0)
})

it('shows a loading state, then a fallback when Google cannot be loaded', async () => {
  mockApi({})
  renderApp('/login')

  expect(await screen.findByText('Loading Google sign-in…')).toBeInTheDocument()
  const script = document.head.querySelector<HTMLScriptElement>('script[src="https://accounts.google.com/gsi/client"]')
  expect(script).not.toBeNull()
  await act(async () => script?.dispatchEvent(new Event('error')))

  expect(await screen.findByText(/Google sign-in couldn't be loaded/)).toBeInTheDocument()
  expect(screen.getByRole('button', { name: 'Sign in' })).toBeInTheDocument()
})

it('creates a customer account with Google from the registration page', async () => {
  stubGoogle()
  const api = mockApi({
    'POST /users/login/google/': {
      status: 201,
      message: 'Account created with Google.',
      data: { user: userWithRole('CUSTOMER'), tokens: { access: 'google-access', refresh: 'google-refresh' }, created: true },
    },
  })
  renderApp('/register')

  await chooseGoogleAccount()

  await waitFor(() => expect(localStorage.getItem('shopsphere.accessToken')).toBe('google-access'))
  expect(api.sent('POST', '/users/login/google/')).toHaveLength(1)
})

it('does not offer Google on the seller registration page', async () => {
  stubGoogle()
  mockApi({})
  renderApp('/register/seller')

  expect(await screen.findByRole('button', { name: 'Create seller account' })).toBeInTheDocument()
  expect(screen.queryByTestId('google-sign-in')).not.toBeInTheDocument()
})

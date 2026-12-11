import { screen, waitFor, within } from '@testing-library/react'
import { beforeEach, describe, expect, it } from 'vitest'

import { mockApi, page } from '../../../test/mockApi'
import { renderApp, signIn, userWithRole } from '../../../test/renderApp'
import type { AdminUser } from '../../../types'

const customer: AdminUser = {
  ...userWithRole('CUSTOMER', { id: 5, first_name: 'Asha', last_name: 'Rao' }),
  account_status: 'ACTIVE',
  status_reason: '',
  suspended_at: null,
  deleted_at: null,
  last_login: null,
  is_protected: false,
  shop: null,
}
const suspended: AdminUser = {
  ...customer,
  account_status: 'SUSPENDED',
  status_reason: 'Fraudulent orders',
  suspended_at: '2026-02-01T00:00:00Z',
}
const deleted: AdminUser = {
  ...customer,
  email: 'deleted-5-ab12cd34@deleted.invalid',
  first_name: 'Deleted user',
  last_name: '',
  phone: '',
  role: 'SELLER',
  account_status: 'DELETED',
  deleted_at: '2026-03-01T00:00:00Z',
  shop: { id: 3, name: 'Asha Handlooms', approval_status: 'CLOSED' },
}
const me = { data: { user: userWithRole('ADMIN', { id: 99 }) } }

beforeEach(signIn)

describe('admin user list', () => {
  it('searches and filters users', async () => {
    const api = mockApi({ 'GET /users/me/': me, 'GET /users/admin/': { data: page([customer]) } })
    const { user } = renderApp('/admin/users')

    expect(await screen.findByRole('link', { name: 'Asha Rao' })).toHaveAttribute('href', '/admin/users/5')
    await user.click(screen.getByRole('button', { name: 'Filter users' }))
    await user.type(screen.getByLabelText('Search'), 'asha')
    await user.selectOptions(screen.getByLabelText('Status'), 'SUSPENDED')
    await user.click(screen.getByRole('button', { name: 'Apply filters' }))

    await waitFor(() => expect(api.sent('GET', '/users/admin/')).toHaveLength(2))
    const query = api.sent('GET', '/users/admin/')[1].query
    expect(query.get('search')).toBe('asha')
    expect(query.get('status')).toBe('SUSPENDED')
  })

  it('lists deleted users when asked', async () => {
    const api = mockApi({ 'GET /users/me/': me, 'GET /users/admin/': { data: page([deleted]) } })
    renderApp('/admin/users?status=DELETED')

    expect(await screen.findByRole('link', { name: 'Deleted user' })).toHaveAttribute('href', '/admin/users/5')
    expect(within(screen.getByRole('table')).getByText('Deleted')).toBeInTheDocument()
    expect(api.sent('GET', '/users/admin/')[0].query.get('status')).toBe('DELETED')
  })

  it('shows error and empty states', async () => {
    let failing = true
    mockApi({
      'GET /users/me/': me,
      'GET /users/admin/': () => (failing ? { status: 500, message: 'Server error' } : { data: page([]) }),
    })
    const { user } = renderApp('/admin/users')

    expect(await screen.findByRole('alert')).toHaveTextContent("We couldn't load the users.")
    failing = false
    await user.click(screen.getByRole('button', { name: 'Try again' }))
    expect(await screen.findByText('No users have registered yet.')).toBeInTheDocument()
  })
})

describe('admin user detail', () => {
  it('requires a reason before suspending', async () => {
    const api = mockApi({
      'GET /users/me/': me,
      'GET /users/admin/5/': { data: { user: customer, actions: [] } },
      'POST /users/admin/5/suspend/': { message: 'User suspended.', data: { user: suspended, actions: [] } },
    })
    const { user } = renderApp('/admin/users/5')

    await user.click(await screen.findByRole('button', { name: 'Suspend user' }))
    const dialog = within(screen.getByRole('dialog'))
    await user.click(dialog.getByRole('button', { name: 'Suspend user' }))
    expect(dialog.getByRole('alert')).toHaveTextContent('Enter a reason')
    expect(api.sent('POST', '/users/admin/5/suspend/')).toHaveLength(0)

    await user.type(dialog.getByLabelText('Reason for suspension'), 'Fraudulent orders')
    await user.click(dialog.getByRole('button', { name: 'Suspend user' }))

    expect(await screen.findByText('User suspended.')).toBeInTheDocument()
    expect(api.sent('POST', '/users/admin/5/suspend/')[0].body).toEqual({ reason: 'Fraudulent orders' })
    expect(screen.getByRole('button', { name: 'Reactivate user' })).toBeInTheDocument()
  })

  it('reactivates without a reason', async () => {
    const api = mockApi({
      'GET /users/me/': me,
      'GET /users/admin/5/': { data: { user: suspended, actions: [] } },
      'POST /users/admin/5/reactivate/': { message: 'User reactivated.', data: { user: customer, actions: [] } },
    })
    const { user } = renderApp('/admin/users/5')

    await user.click(await screen.findByRole('button', { name: 'Reactivate user' }))
    await user.click(within(screen.getByRole('dialog')).getByRole('button', { name: 'Reactivate user' }))

    expect(await screen.findByText('User reactivated.')).toBeInTheDocument()
    expect(api.sent('POST', '/users/admin/5/reactivate/')).toHaveLength(1)
  })

  it('shows a deleted account without actions or contact links', async () => {
    mockApi({ 'GET /users/me/': me, 'GET /users/admin/5/': { data: { user: deleted, actions: [] } } })
    renderApp('/admin/users/5')

    expect(await screen.findByText(/^Deleted on/)).toBeInTheDocument()
    expect(screen.getByText('Closed')).toBeInTheDocument()
    expect(screen.getByText('Removed')).toBeInTheDocument()
    expect(screen.queryByText(deleted.email)).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /Suspend|Deactivate|Reactivate/ })).not.toBeInTheDocument()
  })

  it('offers no status actions for protected accounts', async () => {
    mockApi({
      'GET /users/me/': me,
      'GET /users/admin/7/': { data: { user: { ...customer, id: 7, role: 'ADMIN', is_protected: true }, actions: [] } },
    })
    renderApp('/admin/users/7')

    expect(await screen.findByText('Protected account')).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Suspend user' })).not.toBeInTheDocument()
  })
})

describe('role access', () => {
  it('keeps customers out of the admin area', async () => {
    const api = mockApi({ 'GET /users/me/': { data: { user: userWithRole('CUSTOMER') } } })
    renderApp('/admin/users')

    await waitFor(() => expect(api.sent('GET', '/users/me/')).toHaveLength(1))
    await waitFor(() => expect(screen.queryByText('User management')).not.toBeInTheDocument())
    expect(api.sent('GET', '/users/admin/')).toHaveLength(0)
  })

  it('asks guests to sign in', async () => {
    localStorage.clear()
    sessionStorage.clear()
    const api = mockApi({})
    renderApp('/admin/users')

    expect(await screen.findByLabelText('Password')).toBeInTheDocument()
    expect(api.sent('GET', '/users/admin/')).toHaveLength(0)
  })
})

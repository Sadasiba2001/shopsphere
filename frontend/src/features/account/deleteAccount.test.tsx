import { screen, waitFor, within } from '@testing-library/react'
import { beforeEach, describe, expect, it } from 'vitest'

import { getTokens } from '../../services/api'
import { mockApi } from '../../test/mockApi'
import { renderApp, signIn, userWithRole } from '../../test/renderApp'
import type { Role } from '../../types'

const ENDPOINT = '/users/me/deletion/'
const deletable = { data: { eligibility: { can_delete: true, blockers: [] } } }
const blocked = {
  data: {
    eligibility: {
      can_delete: false,
      blockers: [{ code: 'ACTIVE_ORDERS', message: 'Some orders are still in progress.', count: 2 }],
    },
  },
}

const profileOf = (role: Role) => ({ 'GET /users/me/': { data: { user: userWithRole(role) } } })

type TestUser = ReturnType<typeof renderApp>['user']

async function openDialog(user: TestUser) {
  await user.click(await screen.findByRole('button', { name: 'Delete account' }))
  return screen.findByRole('dialog')
}

async function fillAndSubmit(user: TestUser, confirmation = 'DELETE') {
  await user.type(await screen.findByLabelText(/^Password/), 'secret-pass')
  await user.type(screen.getByLabelText(/Type DELETE to confirm/), confirmation)
  await user.click(within(screen.getByRole('dialog')).getByRole('button', { name: 'Delete account' }))
}

beforeEach(signIn)

describe('delete account', () => {
  it.each<[Role, string]>([
    ['SELLER', '/seller/profile'],
    ['CUSTOMER', '/my-profile'],
  ])('deletes a %s account and signs out', async (role, path) => {
    const api = mockApi({
      ...profileOf(role),
      [`GET ${ENDPOINT}`]: deletable,
      [`POST ${ENDPOINT}`]: { message: 'Your account has been deleted.', data: null },
    })
    const { user } = renderApp(path)

    await openDialog(user)
    await fillAndSubmit(user)

    expect(await screen.findByText('Your account has been deleted.')).toBeInTheDocument()
    expect(api.sent('POST', ENDPOINT)[0].body).toEqual({
      password: 'secret-pass',
      confirmation: 'DELETE',
      reason: '',
    })
    expect(getTokens()).toBeNull()
  })

  it('lists what is blocking the deletion', async () => {
    mockApi({ ...profileOf('SELLER'), [`GET ${ENDPOINT}`]: blocked })
    const { user } = renderApp('/seller/profile')

    await openDialog(user)

    expect(await screen.findByText('Some orders are still in progress. 2 remaining.')).toBeInTheDocument()
    expect(screen.queryByLabelText(/^Password/)).not.toBeInTheDocument()
  })

  it('sends nothing until the confirmation word is exact', async () => {
    const api = mockApi({ ...profileOf('CUSTOMER'), [`GET ${ENDPOINT}`]: deletable })
    const { user } = renderApp('/my-profile')

    await openDialog(user)
    await fillAndSubmit(user, 'delete')

    expect(await screen.findByText('Type DELETE in capital letters.')).toBeInTheDocument()
    expect(api.sent('POST', ENDPOINT)).toHaveLength(0)
  })

  it('keeps the account signed in when the password is wrong', async () => {
    mockApi({
      ...profileOf('CUSTOMER'),
      [`GET ${ENDPOINT}`]: deletable,
      [`POST ${ENDPOINT}`]: { status: 400, errors: { password: ['Password is incorrect.'] } },
    })
    const { user } = renderApp('/my-profile')

    await openDialog(user)
    await fillAndSubmit(user)

    expect(await screen.findByText('Password is incorrect.')).toBeInTheDocument()
    expect(getTokens()).not.toBeNull()
  })

  it('shows the blockers when an order arrives before the deletion is confirmed', async () => {
    let checks = 0
    mockApi({
      ...profileOf('SELLER'),
      [`GET ${ENDPOINT}`]: () => (checks++ === 0 ? deletable : blocked),
      [`POST ${ENDPOINT}`]: { status: 409, message: 'This account cannot be deleted yet.' },
    })
    const { user } = renderApp('/seller/profile')

    await openDialog(user)
    await fillAndSubmit(user)

    expect(await screen.findByText('Some orders are still in progress. 2 remaining.')).toBeInTheDocument()
  })

  it('is not offered to administrators', async () => {
    mockApi(profileOf('ADMIN'))
    renderApp('/admin/profile')

    expect(await screen.findByRole('heading', { name: 'Change password' })).toBeInTheDocument()
    await waitFor(() => expect(screen.queryByRole('button', { name: 'Delete account' })).not.toBeInTheDocument())
  })
})

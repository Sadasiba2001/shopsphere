import { screen, within } from '@testing-library/react'
import { beforeEach, describe, expect, it } from 'vitest'

import { approvedShop } from '../../../test/fixtures'
import { mockApi, page } from '../../../test/mockApi'
import { renderApp, signIn, userWithRole } from '../../../test/renderApp'
import type { AdminShop } from '../../../types'

const shop: AdminShop = {
  ...approvedShop(),
  owner: { id: 7, email: 'seller@example.com', first_name: 'Asha', last_name: 'Rao' },
  reviewed_by: null,
}
const SHOP_PATH = `/shops/admin/${shop.id}/`
const session = { 'GET /users/me/': { data: { user: userWithRole('ADMIN') } } }

beforeEach(signIn)

describe('shop suspension', () => {
  it('requires a reason before suspending', async () => {
    const suspended: AdminShop = { ...shop, approval_status: 'SUSPENDED', suspension_reason: 'Policy review' }
    const api = mockApi({
      ...session,
      [`GET ${SHOP_PATH}`]: { data: { shop } },
      [`POST ${SHOP_PATH}suspend/`]: { message: 'Shop suspended.', data: { shop: suspended } },
    })
    const { user } = renderApp(`/admin/shops/${shop.id}`)

    await user.click(await screen.findByRole('button', { name: /Suspend/ }))
    const dialog = within(screen.getByRole('dialog'))
    await user.click(dialog.getByRole('button', { name: /Suspend/ }))
    expect(dialog.getByRole('alert')).toHaveTextContent('Enter a reason')
    expect(api.sent('POST', `${SHOP_PATH}suspend/`)).toHaveLength(0)

    await user.type(dialog.getByRole('textbox'), 'Policy review')
    await user.click(dialog.getByRole('button', { name: /Suspend/ }))

    expect(await screen.findByText('Policy review')).toBeInTheDocument()
    expect(api.sent('POST', `${SHOP_PATH}suspend/`)[0].body).toEqual({ reason: 'Policy review' })
  })

  it('reactivates a suspended shop', async () => {
    const suspended: AdminShop = { ...shop, approval_status: 'SUSPENDED', suspension_reason: 'Policy review' }
    const api = mockApi({
      ...session,
      [`GET ${SHOP_PATH}`]: { data: { shop: suspended } },
      [`POST ${SHOP_PATH}reactivate/`]: { message: 'Shop reactivated.', data: { shop } },
    })
    const { user } = renderApp(`/admin/shops/${shop.id}`)

    await user.click(await screen.findByRole('button', { name: /Reactivate/ }))
    await user.click(within(screen.getByRole('dialog')).getByRole('button', { name: /Reactivate/ }))

    expect(await screen.findByText('Shop reactivated.')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /Suspend/ })).toBeInTheDocument()
    expect(api.sent('POST', `${SHOP_PATH}reactivate/`)).toHaveLength(1)
  })
})

describe('closed shop', () => {
  const closed: AdminShop = {
    ...shop,
    approval_status: 'CLOSED',
    can_sell: false,
    owner: { id: 7, email: 'deleted-7-ab12cd34@deleted.invalid', first_name: 'Deleted user', last_name: '' },
  }

  it('shows the record without actions or contact links', async () => {
    mockApi({ ...session, [`GET ${SHOP_PATH}`]: { data: { shop: closed } } })
    renderApp(`/admin/shops/${shop.id}`)

    expect(await screen.findByText(/this shop can't be reopened/)).toBeInTheDocument()
    expect(screen.getByText('Removed')).toBeInTheDocument()
    expect(screen.queryByText(closed.owner.email)).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /Approve|Reject|Suspend|Reactivate/ })).not.toBeInTheDocument()
  })

  it('is listed under its own tab', async () => {
    const api = mockApi({ ...session, 'GET /shops/admin/': { data: page([closed]) } })
    const { user } = renderApp('/admin/shops')

    await user.click(await screen.findByRole('tab', { name: 'Closed' }))

    expect(await screen.findByRole('tab', { name: 'Closed', selected: true })).toBeInTheDocument()
    expect(api.sent('GET', '/shops/admin/').at(-1)?.query.get('status')).toBe('CLOSED')
  })
})

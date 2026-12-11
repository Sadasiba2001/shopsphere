import { screen, within } from '@testing-library/react'
import { beforeEach, describe, expect, it } from 'vitest'

import { customerOrder, orderItem } from '../../../test/fixtures'
import { mockApi, page } from '../../../test/mockApi'
import { renderApp, signIn, userWithRole } from '../../../test/renderApp'

const saree = orderItem({ id: 1, product_name: 'Cotton Saree' })
const scarf = orderItem({ id: 2, product_name: 'Silk Scarf' })
const shops = (items: typeof saree[]) => [{ id: 3, name: 'Asha Textiles', items }]
const order = customerOrder({ payment_status: 'PAID', is_payable: false, shops: shops([saree, scarf]) })
const ORDER_PATH = `/customer/orders/${order.id}/`

function mockOrder(current: () => typeof order, history: object[] = [], routes = {}) {
  return mockApi({
    'GET /users/me/': { data: { user: userWithRole('CUSTOMER') } },
    'GET /customer/cart/': { data: { cart: { items: [], item_count: 0 } } },
    'GET /customer/payments/': { data: page([]) },
    [`GET ${ORDER_PATH}`]: () => ({ data: { order: current() } }),
    [`GET ${ORDER_PATH}tracking/`]: { data: { tracking: { items: [], history } } },
    ...routes,
  })
}

beforeEach(signIn)

describe('cancelling order items', () => {
  it('cancels a single item with a reason and refreshes the order', async () => {
    let current = order
    const api = mockOrder(() => current, [], {
      [`POST ${ORDER_PATH}items/2/cancel/`]: () => {
        current = { ...order, shops: shops([saree, { ...scarf, status: 'CANCELLED', can_cancel: false }]) }
        return { message: 'Item cancelled.', data: { order: current } }
      },
    })
    const { user } = renderApp(`/my-orders/${order.id}`)

    await user.click(await screen.findByRole('button', { name: 'Cancel Silk Scarf' }))
    const dialog = within(screen.getByRole('dialog'))
    expect(dialog.getByText(/refund what you paid/)).toBeInTheDocument()
    await user.type(dialog.getByLabelText('Reason (optional)'), 'Ordered twice')
    await user.click(dialog.getByRole('button', { name: 'Cancel item' }))

    expect(await screen.findByText('Item cancelled.')).toBeInTheDocument()
    expect(api.sent('POST', `${ORDER_PATH}items/2/cancel/`)[0].body).toEqual({ reason: 'Ordered twice' })
    expect(screen.queryByRole('button', { name: 'Cancel Silk Scarf' })).not.toBeInTheDocument()
  })

  it('shows who cancelled an item and hides actions for shipped items', async () => {
    const mixed = {
      ...order,
      shops: shops([
        { ...saree, status: 'SHIPPED', can_cancel: false },
        { ...scarf, status: 'CANCELLED', can_cancel: false },
      ]),
    }
    mockOrder(() => mixed, [
      {
        id: 1,
        order_item_id: 2,
        product_name: 'Silk Scarf',
        previous_status: 'PENDING',
        new_status: 'CANCELLED',
        reason: 'Out of stock',
        changed_by_role: 'SELLER',
        created_at: '2026-01-02T00:00:00Z',
      },
    ])
    renderApp(`/my-orders/${order.id}`)

    expect(await screen.findByText('Cancelled by the seller: Out of stock')).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /^Cancel/ })).not.toBeInTheDocument()
  })

  it('refreshes the order when an item already shipped', async () => {
    mockOrder(() => order, [], {
      [`POST ${ORDER_PATH}items/1/cancel/`]: { status: 409, message: 'One or more of these items can no longer be cancelled.' },
    })
    const { user } = renderApp(`/my-orders/${order.id}`)

    await user.click(await screen.findByRole('button', { name: 'Cancel Cotton Saree' }))
    await user.click(within(screen.getByRole('dialog')).getByRole('button', { name: 'Cancel item' }))

    expect(await screen.findByText(/can no longer be cancelled/)).toBeInTheDocument()
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
  })
})

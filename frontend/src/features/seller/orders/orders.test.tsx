import { screen, within } from '@testing-library/react'
import { beforeEach, describe, expect, it } from 'vitest'

import { approvedShop, orderItem, sellerOrder } from '../../../test/fixtures'
import { mockApi } from '../../../test/mockApi'
import { renderApp, signIn, userWithRole } from '../../../test/renderApp'

const items = [orderItem({ id: 1, product_name: 'Cotton Saree' }), orderItem({ id: 2, product_name: 'Silk Scarf' })]
const order = sellerOrder({ items })
const ORDER_PATH = `/orders/seller/${order.id}/`
const session = {
  'GET /users/me/': { data: { user: userWithRole('SELLER') } },
  'GET /shops/me/': { data: { shop: approvedShop() } },
}

beforeEach(signIn)

describe('seller item cancellation', () => {
  it('requires a reason and cancels only the selected items', async () => {
    const api = mockApi({
      ...session,
      [`GET ${ORDER_PATH}`]: { data: { order } },
      [`POST ${ORDER_PATH}cancel/`]: { message: 'Order items cancelled.', data: { order } },
    })
    const { user } = renderApp(`/seller/orders/${order.id}`)

    await user.click(await screen.findByRole('button', { name: 'Cancel items' }))
    const dialog = within(screen.getByRole('dialog'))
    await user.click(dialog.getByLabelText('2 × Cotton Saree'))
    await user.click(dialog.getByRole('button', { name: 'Cancel items' }))
    expect(dialog.getByText('Enter a reason. The customer will see it.')).toBeInTheDocument()
    expect(api.sent('POST', `${ORDER_PATH}cancel/`)).toHaveLength(0)

    await user.type(dialog.getByLabelText('Reason'), 'Out of stock')
    await user.click(dialog.getByRole('button', { name: 'Cancel items' }))

    expect(await screen.findByText('Order items cancelled.')).toBeInTheDocument()
    expect(api.sent('POST', `${ORDER_PATH}cancel/`)[0].body).toEqual({ item_ids: [2], reason: 'Out of stock' })
  })

  it('hides the action when nothing can be cancelled', async () => {
    const shipped = sellerOrder({ items: [orderItem({ status: 'SHIPPED', can_cancel: false })] })
    mockApi({ ...session, [`GET ${ORDER_PATH}`]: { data: { order: shipped } } })
    renderApp(`/seller/orders/${order.id}`)

    expect(await screen.findByRole('button', { name: 'Mark delivered' })).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Cancel items' })).not.toBeInTheDocument()
  })
})

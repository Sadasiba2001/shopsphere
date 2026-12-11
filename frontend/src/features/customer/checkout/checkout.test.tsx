import { screen, within } from '@testing-library/react'
import { beforeEach, describe, expect, it } from 'vitest'

import { customerOrder, deliveryAddress } from '../../../test/fixtures'
import { mockApi, page, type RecordedRequest } from '../../../test/mockApi'
import { renderApp, signIn, userWithRole } from '../../../test/renderApp'

const address = deliveryAddress()
const checkout = {
  address,
  items: [],
  item_count: 2,
  subtotal: '3000.00',
  discount_total: '600.00',
  delivery_charge: '50.00',
  total: '2450.00',
}
const order = customerOrder({ delivery_charge: '50.00', total_amount: '2450.00' })

function mockCheckout(routes = {}) {
  return mockApi({
    'GET /users/me/': { data: { user: userWithRole('CUSTOMER') } },
    'GET /customer/cart/': { data: { cart: { items: [], item_count: 2 } } },
    'GET /customer/addresses/': { data: page([address]) },
    'POST /customer/checkout/preview/': { data: { checkout } },
    ...routes,
  })
}

beforeEach(signIn)

describe('checkout', () => {
  it('shows every part of the total and continues to payment', async () => {
    const api = mockCheckout({
      'POST /customer/orders/': { status: 201, message: 'Order placed successfully.', data: { order } },
      [`GET /customer/orders/${order.id}/`]: { data: { order } },
      'GET /customer/payments/': { data: page([]) },
    })
    const { user } = renderApp('/checkout')

    const summary = within(await screen.findByRole('region', { name: 'Order summary' }))
    expect(summary.getByText('₹50.00')).toBeInTheDocument()
    expect(summary.getByText('−₹600.00')).toBeInTheDocument()
    expect(summary.getByText('₹2,450.00')).toBeInTheDocument()

    await user.click(summary.getByRole('button', { name: 'Place order' }))

    expect(await screen.findByRole('button', { name: 'Pay ₹2,450.00' })).toBeInTheDocument()
    expect(screen.getByText('Order placed successfully.')).toBeInTheDocument()
    expect(api.sent('POST', '/customer/orders/')[0].body).toEqual({
      address_id: address.id,
      customer_notes: '',
      expected_total: '2450.00',
      coupon_code: '',
    })
  })

  it('applies a coupon, explains a rejected one and sends it with the order', async () => {
    const discounted = { ...checkout, coupon_code: 'SAVE10', coupon_discount: '240.00', total: '2210.00' }
    const api = mockCheckout({
      'POST /customer/checkout/preview/': ({ body }: RecordedRequest) => {
        const code = (body as { coupon_code: string }).coupon_code
        if (code === 'OLD') {
          return { status: 400, errors: { coupon_code: ['This coupon has expired.'] } }
        }
        return { data: { checkout: code === 'SAVE10' ? discounted : checkout } }
      },
      'POST /customer/orders/': { status: 409, message: 'The order total has changed.' },
    })
    const { user } = renderApp('/checkout')
    const code = await screen.findByLabelText('Coupon code')

    await user.type(code, 'old')
    await user.click(screen.getByRole('button', { name: 'Apply' }))
    expect(await screen.findByText('This coupon has expired.')).toBeInTheDocument()
    expect(screen.getByText('₹2,450.00')).toBeInTheDocument()

    await user.clear(code)
    await user.type(code, 'save10')
    await user.click(screen.getByRole('button', { name: 'Apply' }))
    expect(await screen.findByText('−₹240.00')).toBeInTheDocument()
    expect(screen.getByText('₹2,210.00')).toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: 'Place order' }))
    expect(await screen.findByRole('button', { name: 'Refresh summary' })).toBeInTheDocument()
    expect(api.sent('POST', '/customer/orders/')[0].body).toMatchObject({
      coupon_code: 'SAVE10',
      expected_total: '2210.00',
    })

    await user.click(screen.getByRole('button', { name: 'Remove coupon' }))
    expect(await screen.findByText('₹2,450.00')).toBeInTheDocument()
  })

  it('removes a coupon that stopped working when the summary is refreshed', async () => {
    let expired = false
    mockCheckout({
      'POST /customer/checkout/preview/': ({ body }: RecordedRequest) => {
        const code = (body as { coupon_code: string }).coupon_code
        if (code && expired) {
          return { status: 400, errors: { coupon_code: ['This coupon has expired.'] } }
        }
        return { data: { checkout: { ...checkout, coupon_code: code, coupon_discount: code ? '240.00' : '0.00' } } }
      },
      'POST /customer/orders/': () => {
        expired = true
        return { status: 400, message: 'This coupon has expired.' }
      },
    })
    const { user } = renderApp('/checkout')
    await user.type(await screen.findByLabelText('Coupon code'), 'SAVE10')
    await user.click(screen.getByRole('button', { name: 'Apply' }))
    await screen.findByText('−₹240.00')

    await user.click(screen.getByRole('button', { name: 'Place order' }))
    await user.click(await screen.findByRole('button', { name: 'Refresh summary' }))

    expect(await screen.findByText('Your coupon was removed')).toBeInTheDocument()
    expect(screen.queryByText('−₹240.00')).not.toBeInTheDocument()
  })

  it('asks the customer to review the summary when the total changed', async () => {
    const api = mockCheckout({
      'POST /customer/orders/': { status: 409, message: 'The order total has changed.' },
    })
    const { user } = renderApp('/checkout')

    await user.click(await screen.findByRole('button', { name: 'Place order' }))
    await user.click(await screen.findByRole('button', { name: 'Refresh summary' }))

    expect(await screen.findByRole('button', { name: 'Place order' })).toBeEnabled()
    expect(api.sent('POST', '/customer/checkout/preview/')).toHaveLength(2)
  })
})

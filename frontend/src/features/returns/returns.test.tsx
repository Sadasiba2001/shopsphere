import { screen, within } from '@testing-library/react'
import { beforeEach, describe, expect, it } from 'vitest'

import { approvedShop, customerOrder, orderItem, returnRequest } from '../../test/fixtures'
import { mockApi, page } from '../../test/mockApi'
import { renderApp, signIn, userWithRole } from '../../test/renderApp'

const CREATED_AT = '2026-01-01T10:00:00Z'
const asUser = (role: 'CUSTOMER' | 'SELLER' | 'ADMIN') => ({
  'GET /users/me/': { data: { user: userWithRole(role) } },
})

beforeEach(signIn)

describe('customer returns', () => {
  const item = orderItem({ status: 'DELIVERED', can_cancel: false, coupon_discount: '100.00' })
  const order = customerOrder({
    status: 'DELIVERED',
    payment_status: 'PAID',
    is_payable: false,
    shops: [{ id: 3, name: 'Asha Textiles', items: [item] }],
  })
  const orderRoutes = {
    ...asUser('CUSTOMER'),
    [`GET /customer/orders/${order.id}/`]: { data: { order } },
    [`GET /customer/orders/${order.id}/tracking/`]: { data: { tracking: { ...order, items: [item], history: [] } } },
    'GET /customer/payments/': { data: page([]) },
  }

  it('requests a return from a delivered order', async () => {
    const created = returnRequest({ actions: ['cancel'] })
    const api = mockApi({
      ...orderRoutes,
      [`GET /customer/returns/order/${order.id}/`]: {
        data: { items: [{ order_item_id: item.id, can_return: true, blocked_reason: null, return_request: null }] },
      },
      'POST /customer/returns/': { status: 201, message: 'Return requested.', data: { return_request: created } },
      [`GET /customer/returns/${created.id}/`]: { data: { return_request: created } },
    })
    const { user } = renderApp(`/my-orders/${order.id}`)

    await user.click(await screen.findByRole('button', { name: `Return ${item.product_name}` }))
    const dialog = within(screen.getByRole('dialog'))
    expect(dialog.getByText(/₹2,300.00/)).toBeInTheDocument()
    await user.click(dialog.getByRole('button', { name: 'Request return' }))
    expect(dialog.getByText('Choose a reason.')).toBeInTheDocument()

    await user.selectOptions(dialog.getByLabelText('Reason'), 'OTHER')
    await user.click(dialog.getByRole('button', { name: 'Request return' }))
    expect(dialog.getByText('Tell us why you want to return this item.')).toBeInTheDocument()
    expect(api.sent('POST', '/customer/returns/')).toHaveLength(0)

    await user.type(dialog.getByLabelText('Details'), 'Wrong size')
    await user.click(dialog.getByRole('button', { name: 'Request return' }))

    expect(await screen.findByText('Return requested.')).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: created.reference })).toBeInTheDocument()
    expect(api.sent('POST', '/customer/returns/')[0].body).toEqual({
      order_item_id: item.id,
      reason: 'OTHER',
      details: 'Wrong size',
    })
  })

  it("explains why an item can't be returned", async () => {
    mockApi({
      ...orderRoutes,
      [`GET /customer/returns/order/${order.id}/`]: {
        data: {
          items: [
            {
              order_item_id: item.id,
              can_return: false,
              blocked_reason: 'The 7-day return period for this item has ended.',
              return_request: null,
            },
          ],
        },
      },
    })
    renderApp(`/my-orders/${order.id}`)

    expect(await screen.findByText('The 7-day return period for this item has ended.')).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /^Return / })).not.toBeInTheDocument()
  })

  it('cancels an open return', async () => {
    const request = returnRequest({ actions: ['cancel'] })
    const path = `/customer/returns/${request.id}/`
    const api = mockApi({
      ...asUser('CUSTOMER'),
      [`GET ${path}`]: { data: { return_request: request } },
      [`POST ${path}cancel/`]: {
        message: 'Return request cancelled.',
        data: { return_request: returnRequest({ status: 'CANCELLED' }) },
      },
    })
    const { user } = renderApp(`/my-returns/${request.id}`)

    await user.click(await screen.findByRole('button', { name: 'Cancel return' }))
    await user.click(within(screen.getByRole('dialog')).getByRole('button', { name: 'Cancel return' }))

    expect(await screen.findByText('Return request cancelled.')).toBeInTheDocument()
    expect(api.sent('POST', `${path}cancel/`)).toHaveLength(1)
    expect(screen.queryByRole('button', { name: 'Cancel return' })).not.toBeInTheDocument()
  })
})

describe('seller returns', () => {
  const request = returnRequest({ actions: ['accept', 'reject'] })
  const path = `/returns/seller/${request.id}/`
  const session = { ...asUser('SELLER'), 'GET /shops/me/': { data: { shop: approvedShop() } } }

  it('lists the returns of the shop', async () => {
    mockApi({ ...session, 'GET /returns/seller/': { data: page([request]) } })
    renderApp('/seller/returns')

    const row = within(await screen.findByRole('row', { name: new RegExp(request.reference) }))
    expect(row.getByText('Damaged or faulty')).toBeInTheDocument()
    expect(row.getByText('Requested')).toBeInTheDocument()
    expect(screen.queryByLabelText('Search')).not.toBeInTheDocument()
  })

  it('needs a reason to dispute a return', async () => {
    const api = mockApi({
      ...session,
      [`GET ${path}`]: { data: { return_request: request } },
      [`POST ${path}reject/`]: {
        message: 'Your objection was saved.',
        data: { return_request: returnRequest({ status: 'SELLER_REJECTED' }) },
      },
    })
    const { user } = renderApp(`/seller/returns/${request.id}`)

    await user.click(await screen.findByRole('button', { name: 'Dispute return' }))
    const dialog = within(screen.getByRole('dialog'))
    await user.click(dialog.getByRole('button', { name: 'Dispute return' }))
    expect(dialog.getByText('Enter a reason. The customer will see it.')).toBeInTheDocument()
    expect(api.sent('POST', `${path}reject/`)).toHaveLength(0)

    await user.type(dialog.getByLabelText('Reason'), 'It left us undamaged.')
    await user.click(dialog.getByRole('button', { name: 'Dispute return' }))

    expect(await screen.findByText('Disputed by seller')).toBeInTheDocument()
    expect(api.sent('POST', `${path}reject/`)[0].body).toEqual({ note: 'It left us undamaged.' })
  })
})

describe('admin returns', () => {
  const approved = returnRequest({ status: 'APPROVED', actions: ['reject', 'complete'] })
  const path = `/returns/admin/${approved.id}/`

  it('completes a return only after the stock choice and offers a failed refund again', async () => {
    const failed = returnRequest({
      status: 'COMPLETED',
      is_restocked: false,
      actions: ['refund'],
      refund: { status: 'FAILED', amount: '2400.00', payment_id: 41 },
    })
    const refunded = { ...failed, actions: [], refund: { status: 'PROCESSED', amount: '2400.00', payment_id: 41 } }
    const api = mockApi({
      ...asUser('ADMIN'),
      [`GET ${path}`]: { data: { return_request: approved } },
      [`POST ${path}complete/`]: {
        message: 'Return completed. The refund failed. Try it again.',
        data: { return_request: failed },
      },
      [`POST ${path}refund/`]: { message: 'The refund was sent.', data: { return_request: refunded } },
    })
    const { user } = renderApp(`/admin/returns/${approved.id}`)

    await user.click(await screen.findByRole('button', { name: 'Complete and refund' }))
    const dialog = within(screen.getByRole('dialog'))
    await user.click(dialog.getByRole('button', { name: 'Complete and refund' }))
    expect(dialog.getByText('Choose whether the item can be sold again.')).toBeInTheDocument()
    expect(api.sent('POST', `${path}complete/`)).toHaveLength(0)

    await user.click(dialog.getByLabelText("No, it can't be sold again"))
    await user.click(dialog.getByRole('button', { name: 'Complete and refund' }))
    expect(await screen.findByText('Return completed. The refund failed. Try it again.')).toBeInTheDocument()
    expect(api.sent('POST', `${path}complete/`)[0].body).toEqual({ note: '', restock: false })

    await user.click(screen.getByRole('button', { name: 'Send refund again' }))
    await user.click(within(screen.getByRole('dialog')).getByRole('button', { name: 'Send refund again' }))
    expect(await screen.findByText('The refund was sent.')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'View payment' })).toHaveAttribute('href', '/admin/payments/41')
  })

  it('refreshes the return when it changed in the meantime', async () => {
    let current = returnRequest({ actions: ['approve', 'reject'] })
    mockApi({
      ...asUser('ADMIN'),
      [`GET ${path}`]: () => ({ data: { return_request: current } }),
      [`POST ${path}approve/`]: () => {
        current = returnRequest({
          status: 'CANCELLED',
          history: [
            {
              id: 2,
              previous_status: 'REQUESTED',
              new_status: 'CANCELLED',
              note: '',
              changed_by_role: 'CUSTOMER',
              changed_by: { id: 5, email: 'buyer@example.com', role: 'CUSTOMER' },
              created_at: CREATED_AT,
            },
          ],
        })
        return { status: 409, message: "This return request can't be approved in its current status." }
      },
    })
    const { user } = renderApp(`/admin/returns/${approved.id}`)

    await user.click(await screen.findByRole('button', { name: 'Approve return' }))
    await user.click(within(screen.getByRole('dialog')).getByRole('button', { name: 'Approve return' }))

    expect(await screen.findByText(/The return has been refreshed/)).toBeInTheDocument()
    expect(await screen.findByText(/buyer@example.com \(customer\)/)).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Approve return' })).not.toBeInTheDocument()
  })
})

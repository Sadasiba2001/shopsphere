import { screen } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { customerOrder, orderPayment } from '../../../test/fixtures'
import { mockApi, page } from '../../../test/mockApi'
import { renderApp, signIn, userWithRole } from '../../../test/renderApp'
import type { Payment } from '../../../types'

type Behaviour = 'complete' | 'dismiss' | 'fail'

const order = customerOrder()
const confirmation = {
  razorpay_order_id: 'order_test001',
  razorpay_payment_id: 'pay_test001',
  razorpay_signature: 'signature',
}
const checkout = {
  payment_id: 31,
  payment_reference: 'PAY-20260101-ABC',
  order_id: order.id,
  razorpay_order_id: 'order_test001',
  razorpay_key_id: 'rzp_test_key',
  amount: 240000,
  currency: 'INR',
  status: 'PENDING',
}

function stubRazorpay(behaviour: Behaviour) {
  const opened = vi.fn()
  class FakeRazorpay {
    private failed?: (response: unknown) => void
    private readonly options: {
      handler: (response: typeof confirmation) => void
      modal: { ondismiss: () => void }
    }

    constructor(options: FakeRazorpay['options']) {
      this.options = options
    }

    on(_event: string, handler: (response: unknown) => void) {
      this.failed = handler
    }

    open() {
      opened(this.options)
      if (behaviour === 'complete') {
        this.options.handler(confirmation)
        return
      }
      if (behaviour === 'fail') {
        this.failed?.({ error: { metadata: { payment_id: 'pay_failed' } } })
      }
      this.options.modal.ondismiss()
    }
  }
  vi.stubGlobal('Razorpay', FakeRazorpay)
  return opened
}

function mockPaymentApi(payments: Payment[] = [], routes = {}) {
  return mockApi({
    'GET /users/me/': { data: { user: userWithRole('CUSTOMER') } },
    'GET /customer/cart/': { data: { cart: { items: [], item_count: 0 } } },
    [`GET /customer/orders/${order.id}/`]: { data: { order } },
    [`GET /customer/orders/${order.id}/tracking/`]: { data: { tracking: { history: [], items: [] } } },
    'GET /customer/payments/': { data: page(payments) },
    'POST /customer/payments/initiate/': { status: 201, data: { payment: checkout } },
    ...routes,
  })
}

beforeEach(signIn)

describe('paying for an order', () => {
  it('shows success only after the backend verifies the payment', async () => {
    const opened = stubRazorpay('complete')
    const api = mockPaymentApi([], {
      'POST /customer/payments/verify/': { data: { payment: orderPayment({ status: 'SUCCESS' }) } },
    })
    const { user } = renderApp(`/my-orders/${order.id}/payment`)

    await user.click(await screen.findByRole('button', { name: /^Pay ₹/ }))

    expect(await screen.findByText('Payment received.')).toBeInTheDocument()
    expect(api.sent('POST', '/customer/payments/initiate/')[0].body).toEqual({ order_id: order.id })
    expect(api.sent('POST', '/customer/payments/verify/')[0].body).toEqual(confirmation)
    expect(opened.mock.calls[0][0]).toMatchObject({ key: 'rzp_test_key', amount: 240000, order_id: 'order_test001' })
  })

  it('blocks paying again when the result is unknown and recovers with a status check', async () => {
    stubRazorpay('complete')
    mockPaymentApi([], {
      'POST /customer/payments/verify/': { status: 502, message: 'The payment gateway could not be reached.' },
      'POST /customer/payments/31/sync/': { data: { payment: orderPayment({ status: 'SUCCESS' }) } },
    })
    const { user } = renderApp(`/my-orders/${order.id}/payment`)

    await user.click(await screen.findByRole('button', { name: /^Pay ₹/ }))

    expect(await screen.findByText("We're still confirming your payment.")).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /₹/ })).not.toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: 'Check payment status' }))
    expect(await screen.findByText('Payment received.')).toBeInTheDocument()
  })

  it('reports a failed attempt and lets the customer try again', async () => {
    stubRazorpay('fail')
    const api = mockPaymentApi([], {
      'POST /customer/payments/failure/': {
        data: { payment: orderPayment({ status: 'FAILED', failure_reason: 'Card declined.' }) },
      },
    })
    const { user } = renderApp(`/my-orders/${order.id}/payment`)

    await user.click(await screen.findByRole('button', { name: /^Pay ₹/ }))

    expect(await screen.findByText(/Card declined/)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /^Try again ₹/ })).toBeEnabled()
    expect(api.sent('POST', '/customer/payments/failure/')[0].body).toEqual({
      razorpay_order_id: 'order_test001',
      razorpay_payment_id: 'pay_failed',
    })
  })

  it('keeps the order payable when the window is closed', async () => {
    stubRazorpay('dismiss')
    const api = mockPaymentApi()
    const { user } = renderApp(`/my-orders/${order.id}/payment`)

    await user.click(await screen.findByRole('button', { name: /^Pay ₹/ }))

    expect(await screen.findByText('Payment not completed.')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /^Pay ₹/ })).toBeEnabled()
    expect(api.sent('POST', '/customer/payments/verify/')).toHaveLength(0)
  })

  it('shows the backend message when online payments are unavailable', async () => {
    stubRazorpay('complete')
    mockPaymentApi([], {
      'POST /customer/payments/initiate/': { status: 503, message: 'Online payments are not configured.' },
    })
    const { user } = renderApp(`/my-orders/${order.id}/payment`)

    await user.click(await screen.findByRole('button', { name: /^Pay ₹/ }))

    expect(await screen.findByText(/Online payments are not configured/)).toBeInTheDocument()
  })
})

describe('order payment details', () => {
  it('shows payments, refunds and the pay link', async () => {
    const payment = orderPayment({
      status: 'PARTIALLY_REFUNDED',
      refunds: [
        {
          id: 1,
          reference: 'RFD-1',
          amount: '100.00',
          status: 'PROCESSED',
          reason: 'Item cancelled',
          razorpay_refund_id: 'rfnd_1',
          created_at: '2026-01-02T00:00:00Z',
          updated_at: '2026-01-02T00:00:00Z',
        },
      ],
    })
    mockPaymentApi([payment])
    renderApp(`/my-orders/${order.id}`)

    expect(await screen.findByText(/Refund of ₹100/)).toBeInTheDocument()
    expect(screen.getByText('Item cancelled')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: /^Pay ₹/ })).toHaveAttribute('href', `/my-orders/${order.id}/payment`)
  })
})

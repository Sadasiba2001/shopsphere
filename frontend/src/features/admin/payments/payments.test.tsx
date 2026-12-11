import { screen, within } from '@testing-library/react'
import { beforeEach, describe, expect, it } from 'vitest'

import { adminPayment, adminRefund } from '../../../test/fixtures'
import { mockApi, page } from '../../../test/mockApi'
import { renderApp, signIn, userWithRole } from '../../../test/renderApp'

const session = { 'GET /users/me/': { data: { user: userWithRole('ADMIN') } } }
const DETAIL_PATH = '/payments/admin/31/'

beforeEach(signIn)

describe('admin payments', () => {
  it('lists payments and applies filters', async () => {
    const api = mockApi({ ...session, 'GET /payments/admin/': { data: page([adminPayment()]) } })
    const { user } = renderApp('/admin/payments')

    expect(await screen.findByText('buyer@example.com')).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Filter payments' }))
    await user.selectOptions(screen.getByLabelText('Status'), 'FAILED')
    await user.click(screen.getByRole('button', { name: 'Apply filters' }))

    await screen.findByText('buyer@example.com')
    expect(api.sent('GET', '/payments/admin/').at(-1)?.query.get('status')).toBe('FAILED')
  })

  it('validates and sends a partial refund', async () => {
    const api = mockApi({
      ...session,
      [`GET ${DETAIL_PATH}`]: { data: { payment: adminPayment() } },
      'POST /payments/admin/refunds/': {
        status: 201,
        message: 'Refund requested successfully.',
        data: { refund: adminRefund() },
      },
    })
    const { user } = renderApp('/admin/payments/31')

    await user.click(await screen.findByRole('button', { name: 'Refund' }))
    const dialog = within(screen.getByRole('dialog'))
    const amount = dialog.getByLabelText('Amount (₹)')
    await user.clear(amount)
    await user.type(amount, '5000')
    await user.click(dialog.getByRole('button', { name: 'Refund' }))
    expect(dialog.getByText(/or less/)).toBeInTheDocument()
    expect(dialog.getByText(/Enter a reason/)).toBeInTheDocument()

    await user.clear(amount)
    await user.type(amount, '100.50')
    await user.type(dialog.getByLabelText('Reason'), 'Damaged box')
    await user.click(dialog.getByRole('button', { name: 'Refund' }))

    expect(await screen.findByText('Refund requested successfully.')).toBeInTheDocument()
    expect(api.sent('POST', '/payments/admin/refunds/')[0].body).toEqual({
      payment_id: 31,
      amount: '100.50',
      reason: 'Damaged box',
    })
  })

  it('retries a failed refund', async () => {
    const api = mockApi({
      ...session,
      [`GET ${DETAIL_PATH}`]: {
        data: { payment: adminPayment({ refunds: [adminRefund({ status: 'FAILED', failure_reason: 'Low balance' })] }) },
      },
      'POST /payments/admin/refunds/41/retry/': { status: 201, message: 'Refund requested.', data: { refund: adminRefund() } },
    })
    const { user } = renderApp('/admin/payments/31')

    expect(await screen.findByText('Low balance')).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Retry refund' }))

    expect(await screen.findByText('Refund requested.')).toBeInTheDocument()
    expect(api.sent('POST', '/payments/admin/refunds/41/retry/')).toHaveLength(1)
  })
})

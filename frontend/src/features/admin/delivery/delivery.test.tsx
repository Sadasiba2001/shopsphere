import { screen } from '@testing-library/react'
import { beforeEach, describe, expect, it } from 'vitest'

import { mockApi, page } from '../../../test/mockApi'
import { renderApp, signIn, userWithRole } from '../../../test/renderApp'

const PRICING_PATH = '/delivery/admin/pricing/'
const pricing = {
  id: 1,
  charge: '50.00',
  free_delivery_minimum: '999.00',
  created_by: { id: 1, email: 'admin@example.com' },
  created_at: '2026-01-01T00:00:00Z',
}

beforeEach(signIn)

describe('delivery pricing', () => {
  it('validates and saves new pricing', async () => {
    const api = mockApi({
      'GET /users/me/': { data: { user: userWithRole('ADMIN') } },
      [`GET ${PRICING_PATH}`]: { data: page([pricing]) },
      [`POST ${PRICING_PATH}`]: { status: 201, message: 'Delivery pricing updated.', data: { pricing } },
    })
    const { user } = renderApp('/admin/delivery')
    const charge = await screen.findByLabelText('Delivery charge per order (₹)')
    expect(charge).toHaveValue('50.00')

    await user.clear(charge)
    await user.type(charge, '-5')
    await user.click(screen.getByRole('button', { name: 'Save pricing' }))
    expect(screen.getByText(/Enter 0 or more/)).toBeInTheDocument()
    expect(api.sent('POST', PRICING_PATH)).toHaveLength(0)

    await user.clear(charge)
    await user.type(charge, '60')
    await user.clear(screen.getByLabelText('Free delivery from (₹)'))
    await user.click(screen.getByRole('button', { name: 'Save pricing' }))

    expect(await screen.findByText('Delivery pricing updated.')).toBeInTheDocument()
    expect(api.sent('POST', PRICING_PATH)[0].body).toEqual({ charge: '60', free_delivery_minimum: null })
  })
})

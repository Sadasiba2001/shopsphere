import { screen, within } from '@testing-library/react'
import { beforeEach, describe, expect, it } from 'vitest'

import { coupon, managedProduct } from '../../../test/fixtures'
import { mockApi, page } from '../../../test/mockApi'
import { renderApp, signIn, userWithRole } from '../../../test/renderApp'

const saved = coupon()
const COUPON_PATH = `/coupons/admin/${saved.id}/`
const session = { 'GET /users/me/': { data: { user: userWithRole('ADMIN') } } }

beforeEach(signIn)

describe('coupon management', () => {
  it('lists coupons with their discount, usage and status', async () => {
    mockApi({ ...session, 'GET /coupons/admin/': { data: page([coupon({ usage_limit: 5, state: 'EXPIRED' })]) } })
    renderApp('/admin/coupons')

    const row = within(await screen.findByRole('row', { name: /SAVE10/ }))
    expect(row.getByText('10%, up to ₹200.00')).toBeInTheDocument()
    expect(row.getByText('3 of 5')).toBeInTheDocument()
    expect(row.getByText('Expired')).toBeInTheDocument()
  })

  it('validates and creates a coupon for chosen products', async () => {
    const api = mockApi({
      ...session,
      'GET /products/admin/': { data: page([managedProduct()]) },
      'POST /coupons/admin/': { status: 201, message: 'Coupon created.', data: { coupon: saved } },
      [`GET ${COUPON_PATH}`]: { data: { coupon: saved } },
    })
    const { user } = renderApp('/admin/coupons/new')

    await user.type(await screen.findByLabelText('Code'), 'save10')
    await user.type(screen.getByLabelText('Discount (%)'), '150')
    await user.click(screen.getByRole('button', { name: 'Create coupon' }))
    expect(screen.getByText('Enter a percentage up to 100.')).toBeInTheDocument()
    expect(api.sent('POST', '/coupons/admin/')).toHaveLength(0)

    await user.clear(screen.getByLabelText('Discount (%)'))
    await user.type(screen.getByLabelText('Discount (%)'), '10')
    await user.type(screen.getByLabelText('Products'), 'cotton{Enter}')
    await user.click(await screen.findByRole('button', { name: 'Add Cotton Saree' }))
    await user.click(screen.getByRole('button', { name: 'Create coupon' }))

    expect(await screen.findByText('Coupon created.')).toBeInTheDocument()
    expect(api.sent('GET', '/products/admin/')[0].query.get('search')).toBe('cotton')
    expect(api.sent('POST', '/coupons/admin/')[0].body).toEqual({
      code: 'SAVE10',
      description: '',
      discount_type: 'PERCENTAGE',
      discount_value: '10',
      maximum_discount: null,
      minimum_order_amount: '0',
      ends_at: null,
      usage_limit: null,
      usage_limit_per_customer: 1,
      products: [11],
      categories: [],
      shops: [],
    })
  })

  it('edits a coupon without changing its saved dates and deactivates it', async () => {
    const api = mockApi({
      ...session,
      [`GET ${COUPON_PATH}`]: { data: { coupon: saved } },
      [`PATCH ${COUPON_PATH}`]: { message: 'Coupon updated.', data: { coupon: saved } },
      [`POST ${COUPON_PATH}deactivate/`]: {
        message: 'Coupon deactivated.',
        data: { coupon: coupon({ is_active: false, state: 'INACTIVE' }) },
      },
    })
    const { user } = renderApp(`/admin/coupons/${saved.id}`)

    expect(await screen.findByLabelText('Code')).toBeDisabled()
    await user.selectOptions(screen.getByLabelText('Discount type'), 'FIXED')
    await user.click(screen.getByRole('button', { name: 'Save changes' }))
    expect(await screen.findByText('Coupon updated.')).toBeInTheDocument()
    expect(api.sent('PATCH', COUPON_PATH)[0].body).toMatchObject({
      discount_type: 'FIXED',
      maximum_discount: null,
      starts_at: saved.starts_at,
    })

    await user.click(screen.getByRole('button', { name: 'Deactivate coupon' }))
    await user.click(within(screen.getByRole('dialog')).getByRole('button', { name: 'Deactivate coupon' }))
    expect(await screen.findByText('Coupon deactivated.')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Activate coupon' })).toBeInTheDocument()
  })
})

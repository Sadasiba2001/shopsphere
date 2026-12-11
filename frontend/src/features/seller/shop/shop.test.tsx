import { screen, within } from '@testing-library/react'
import { beforeEach, describe, expect, it } from 'vitest'

import { approvedShop } from '../../../test/fixtures'
import { mockApi } from '../../../test/mockApi'
import { renderApp, signIn, userWithRole } from '../../../test/renderApp'
import type { Shop } from '../../../types'

const session = { 'GET /users/me/': { data: { user: userWithRole('SELLER') } } }

beforeEach(signIn)

describe('seller shop status', () => {
  it('resubmits a rejected shop without changing any details', async () => {
    const rejected = approvedShop({ approval_status: 'REJECTED', can_sell: false, rejection_reason: 'Unclear address' })
    const pending: Shop = { ...rejected, approval_status: 'PENDING', rejection_reason: '' }
    const api = mockApi({
      ...session,
      'GET /shops/me/': { data: { shop: rejected } },
      'POST /shops/me/resubmit/': { message: 'Shop resubmitted for approval.', data: { shop: pending } },
    })
    const { user } = renderApp(`/seller/shop/${approvedShop().id}`)

    expect(await screen.findByText('Unclear address')).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: /Resubmit/ }))
    await user.click(within(screen.getByRole('dialog')).getByRole('button', { name: /Resubmit/ }))

    expect(await screen.findByText('Waiting for approval')).toBeInTheDocument()
    expect(api.sent('POST', '/shops/me/resubmit/')).toHaveLength(1)
    expect(api.sent('PATCH', '/shops/me/')).toHaveLength(0)
  })

  it('shows the suspension reason and locks editing', async () => {
    const suspended = approvedShop({
      approval_status: 'SUSPENDED',
      can_sell: false,
      suspension_reason: 'Repeated late deliveries',
      suspended_at: '2026-02-01T00:00:00Z',
    })
    mockApi({ ...session, 'GET /shops/me/': { data: { shop: suspended } } })
    renderApp(`/seller/shop/${approvedShop().id}`)

    expect(await screen.findByText('Repeated late deliveries')).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /Edit/ })).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /submit/i })).not.toBeInTheDocument()
  })
})

describe('seller shop list', () => {
  it('shows the empty state and creates a shop from the dialog', async () => {
    const draft = approvedShop({ name: 'Neel Ceramics', approval_status: 'DRAFT', can_sell: false })
    const api = mockApi({
      ...session,
      'GET /shops/me/': { status: 404, message: "You don't have a shop yet." },
      'POST /shops/': { status: 201, message: 'Shop created.', data: { shop: draft } },
    })
    const { user } = renderApp('/seller/shop')

    expect(await screen.findByText('No shop yet')).toBeInTheDocument()
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: 'Add new shop' }))
    const dialog = within(screen.getByRole('dialog', { name: 'Add new shop' }))
    await user.type(dialog.getByLabelText(/Shop name/), 'Neel Ceramics')
    await user.click(dialog.getByRole('button', { name: 'Create shop' }))

    expect(await screen.findByRole('link', { name: 'Neel Ceramics' })).toHaveAttribute('href', `/seller/shop/${draft.id}`)
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
    expect(api.sent('POST', '/shops/')).toHaveLength(1)
  })

  it('lists the existing shop and blocks adding a second one', async () => {
    const shop = approvedShop()
    mockApi({ ...session, 'GET /shops/me/': { data: { shop } } })
    renderApp('/seller/shop')

    const table = within(await screen.findByRole('table', { name: 'Your shops' }))
    expect(table.getByRole('link', { name: shop.name })).toBeInTheDocument()
    expect(table.getByRole('link', { name: 'View' })).toHaveAttribute('href', `/seller/shop/${shop.id}`)
    expect(screen.getByRole('button', { name: 'Add new shop' })).toBeDisabled()
  })
})

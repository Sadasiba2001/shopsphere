import { screen, waitFor } from '@testing-library/react'
import { beforeEach, describe, expect, it } from 'vitest'

import { approvedShop } from '../../test/fixtures'
import { mockApi, page } from '../../test/mockApi'
import { renderApp, signIn, userWithRole } from '../../test/renderApp'
import type { Role } from '../../types'

type SortCase = [path: string, role: Role, api: string, menu: string, option: string, ordering: string]

const CASES: SortCase[] = [
  ['/seller/inventory', 'SELLER', '/inventory/my/', 'Sort stock: Newest first', 'Stock: low to high', 'quantity'],
  ['/seller/inventory/low-stock', 'SELLER', '/inventory/my/low-stock/', 'Sort stock: Stock: low to high', 'Name A–Z', 'name'],
  ['/seller/orders', 'SELLER', '/orders/seller/', 'Sort orders: Newest first', 'Oldest first', 'oldest'],
  ['/seller/reviews', 'SELLER', '/reviews/seller/', 'Sort reviews: Newest first', 'Rating: low to high', 'rating'],
  ['/seller/returns', 'SELLER', '/returns/seller/', 'Sort returns: Newest first', 'Amount: high to low', '-amount'],
  ['/admin/inventory', 'ADMIN', '/inventory/admin/', 'Sort inventory: Newest first', 'Stock: high to low', '-quantity'],
  ['/admin/inventory/low-stock', 'ADMIN', '/inventory/admin/low-stock/', 'Sort inventory: Stock: low to high', 'Newest first', 'newest'],
  ['/admin/inventory/movements', 'ADMIN', '/inventory/admin/movements/', 'Sort stock movements: Newest first', 'Oldest first', 'oldest'],
  ['/admin/orders', 'ADMIN', '/orders/admin/', 'Sort orders: Newest first', 'Amount: high to low', '-amount'],
  ['/admin/payments', 'ADMIN', '/payments/admin/', 'Sort payments: Newest first', 'Amount: low to high', 'amount'],
  ['/admin/returns', 'ADMIN', '/returns/admin/', 'Sort returns: Newest first', 'Oldest first', 'oldest'],
  ['/admin/reviews', 'ADMIN', '/reviews/admin/', 'Sort reviews: Newest first', 'Rating: high to low', '-rating'],
  ['/admin/coupons', 'ADMIN', '/coupons/admin/', 'Sort coupons: Newest first', 'Code A–Z', 'code'],
  ['/admin/users', 'ADMIN', '/users/admin/', 'Sort users: Newest first', 'Name Z–A', '-name'],
  ['/admin/shops', 'ADMIN', '/shops/admin/', 'Sort shops: Newest first', 'Name A–Z', 'name'],
]

beforeEach(signIn)

describe('list sorting', () => {
  it.each(CASES)('%s as %s sends the chosen order', async (path, role, apiPath, menu, option, ordering) => {
    const api = mockApi({
      'GET /users/me/': { data: { user: userWithRole(role) } },
      'GET /shops/me/': { data: { shop: approvedShop() } },
      'GET /categories/': { data: page([]) },
      'GET /categories/admin/tree/': { data: { categories: [] } },
      [`GET ${apiPath}`]: { data: page([]) },
    })
    const { user } = renderApp(`${path}?page=2`)
    const orderings = () => api.sent('GET', apiPath).map((request) => request.query.get('ordering'))

    await user.click(await screen.findByRole('button', { name: menu }))
    expect(orderings()).toEqual([null])
    await user.click(screen.getByRole('button', { name: option }))

    await waitFor(() => expect(orderings()).toEqual([null, ordering]))
    expect(api.sent('GET', apiPath).at(-1)?.query.get('page')).toBe('1')
  })
})

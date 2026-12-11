import { screen } from '@testing-library/react'
import { beforeEach, expect, it } from 'vitest'

import { adminReview, approvedShop } from '../../../test/fixtures'
import { mockApi, page } from '../../../test/mockApi'
import { renderApp, signIn, userWithRole } from '../../../test/renderApp'

beforeEach(signIn)

it('shows product reviews to the seller without any way to change them', async () => {
  mockApi({
    'GET /users/me/': { data: { user: userWithRole('SELLER') } },
    'GET /shops/me/': { data: { shop: approvedShop() } },
    'GET /reviews/seller/': { data: page([adminReview()]) },
  })
  renderApp('/seller/reviews')

  expect(await screen.findByText('Soft cotton and true colours.')).toBeInTheDocument()
  expect(screen.getByRole('link', { name: 'Cotton Saree' })).toHaveAttribute('href', '/seller/products/11')
  expect(screen.queryByRole('button', { name: /edit|delete|deactivate/i })).not.toBeInTheDocument()
})

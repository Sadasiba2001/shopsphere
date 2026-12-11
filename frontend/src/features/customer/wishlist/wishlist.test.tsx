import { screen } from '@testing-library/react'
import { beforeEach, describe, expect, it } from 'vitest'

import { managedProduct } from '../../../test/fixtures'
import { mockApi, page } from '../../../test/mockApi'
import { renderApp, signIn, userWithRole } from '../../../test/renderApp'
import type { WishlistItem } from '../../../types'

const product = managedProduct()
const IDS_PATH = '/customer/wishlist/product-ids/'
const session = { 'GET /users/me/': { data: { user: userWithRole('CUSTOMER') } } }

function wishlistItem(overrides: Partial<WishlistItem> = {}): WishlistItem {
  return { id: 71, product, is_available: true, created_at: '2026-01-01T00:00:00Z', ...overrides }
}

describe('wishlist', () => {
  it('adds and removes a product from its page', async () => {
    signIn()
    let productIds: number[] = []
    const api = mockApi({
      ...session,
      [`GET /products/${product.slug}/`]: { data: { product } },
      [`GET ${IDS_PATH}`]: () => ({ data: { product_ids: productIds } }),
      'POST /customer/wishlist/': () => {
        productIds = [product.id]
        return { status: 201, message: 'Added to your wishlist.', data: { item: wishlistItem() } }
      },
      [`DELETE /customer/wishlist/${product.id}/`]: () => {
        productIds = []
        return { message: 'Removed from your wishlist.' }
      },
    })
    const { user } = renderApp(`/products/${product.slug}`)

    await user.click(await screen.findByRole('button', { name: 'Add Cotton Saree to wishlist' }))
    const saved = await screen.findByRole('button', { name: 'Remove Cotton Saree from wishlist' })
    expect(saved).toHaveAttribute('aria-pressed', 'true')
    expect(api.sent('POST', '/customer/wishlist/')[0].body).toEqual({ product_id: product.id })

    await user.click(saved)
    expect(await screen.findByRole('button', { name: 'Add Cotton Saree to wishlist' })).toBeInTheDocument()
  })

  it('shows products that are already saved', async () => {
    signIn()
    mockApi({
      ...session,
      [`GET /products/${product.slug}/`]: { data: { product } },
      [`GET ${IDS_PATH}`]: { data: { product_ids: [product.id] } },
    })
    renderApp(`/products/${product.slug}`)

    expect(await screen.findByText('In your wishlist')).toBeInTheDocument()
  })

  it('sends guests to the sign-in page', async () => {
    mockApi({ [`GET /products/${product.slug}/`]: { data: { product } } })
    const { user } = renderApp(`/products/${product.slug}`)

    await user.click(await screen.findByRole('button', { name: 'Add Cotton Saree to wishlist' }))

    expect(await screen.findByLabelText(/Email/)).toBeInTheDocument()
  })
})

describe('wishlist page', () => {
  beforeEach(signIn)

  it('lists unavailable products without a cart action and removes them', async () => {
    const items = [wishlistItem({ is_available: false })]
    const api = mockApi({
      ...session,
      [`GET ${IDS_PATH}`]: { data: { product_ids: [product.id] } },
      'GET /customer/wishlist/': () => ({ data: page(items) }),
      [`DELETE /customer/wishlist/${product.id}/`]: () => {
        items.pop()
        return { message: 'Removed from your wishlist.' }
      },
    })
    const { user } = renderApp('/my-wishlist')

    expect(await screen.findByText('No longer available')).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /to cart/ })).not.toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Remove Cotton Saree from wishlist' }))

    expect(await screen.findByText('Your wishlist is empty.')).toBeInTheDocument()
    expect(api.sent('DELETE', `/customer/wishlist/${product.id}/`)).toHaveLength(1)
  })

  it('adds an available product to the cart', async () => {
    const api = mockApi({
      ...session,
      [`GET ${IDS_PATH}`]: { data: { product_ids: [product.id] } },
      'GET /customer/wishlist/': { data: page([wishlistItem()]) },
      'POST /customer/cart/items/': { data: { cart: { items: [], item_count: 1 } } },
    })
    const { user } = renderApp('/my-wishlist')

    await user.click(await screen.findByRole('button', { name: 'Add Cotton Saree to cart' }))

    expect(await screen.findByText('Cotton Saree was added to your cart.')).toBeInTheDocument()
    expect(api.sent('POST', '/customer/cart/items/')[0].body).toEqual({ product_id: product.id, quantity: 1 })
  })
})

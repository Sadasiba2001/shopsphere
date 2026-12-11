import { screen, waitFor } from '@testing-library/react'
import { beforeEach, describe, expect, it } from 'vitest'

import { managedProduct, productImage, productOption } from '../../../test/fixtures'
import { mockApi, page } from '../../../test/mockApi'
import { renderApp, signIn, userWithRole } from '../../../test/renderApp'
import type { Cart, CartLine } from '../../../types'

const product = managedProduct({
  has_options: true,
  images: [productImage({ id: 1, is_primary: true }), productImage({ id: 2, color: 'Blue', alt_text: 'Blue saree' })],
  variants: [
    productOption({ id: 5, size: 'M', color: 'Red' }),
    productOption({ id: 6, size: 'L', color: 'Red', in_stock: false }),
    productOption({ id: 7, size: 'M', color: 'Blue' }),
  ],
})

const emptyCart: Cart = {
  items: [],
  item_count: 0,
  subtotal: '0.00',
  discount_total: '0.00',
  delivery_charge: '0.00',
  total: '0.00',
  has_issues: false,
}

function cartLine(overrides: Partial<CartLine> = {}): CartLine {
  return {
    id: 1,
    product,
    variant: { id: 7, size: 'M', color: 'Blue', label: 'Blue, M', is_active: true },
    thumbnail: null,
    quantity: 1,
    original_unit_price: '1500.00',
    unit_price: '1200.00',
    discount: '300.00',
    item_total: '1200.00',
    status: 'AVAILABLE',
    is_available: true,
    problem: null,
    ...overrides,
  }
}

const base = {
  'GET /users/me/': { data: { user: userWithRole('CUSTOMER') } },
  'GET /customer/cart/': { data: { cart: emptyCart } },
  'GET /customer/wishlist/product-ids/': { data: { product_ids: [] } },
  'GET /categories/tree/': { data: { categories: [] } },
  [`GET /products/${product.slug}/`]: { data: { product } },
  [`GET /products/${product.slug}/reviews/`]: { data: page([]) },
  [`GET /shops/${product.shop.slug}/products/`]: { data: page([]) },
}

beforeEach(signIn)

describe('choosing a size and colour', () => {
  it('asks for a choice, shows the colour photo and adds the chosen option', async () => {
    const api = mockApi({
      ...base,
      'POST /customer/cart/items/': { data: { cart: { ...emptyCart, items: [cartLine()], item_count: 1 } } },
    })
    const { user } = renderApp(`/products/${product.slug}`)

    await user.click(await screen.findByRole('button', { name: 'Add to cart' }))
    expect(await screen.findByText('Choose a colour and size first.')).toBeInTheDocument()
    expect(api.sent('POST', '/customer/cart/items/')).toHaveLength(0)

    await user.click(screen.getByRole('radio', { name: 'Blue' }))
    expect(screen.getByRole('img', { name: 'Blue saree' })).toBeInTheDocument()
    expect(screen.getByRole('radio', { name: /^L.*not available/ })).toBeDisabled()
    await user.click(screen.getByRole('radio', { name: 'M' }))
    await user.click(screen.getByRole('button', { name: 'Add to cart' }))

    await waitFor(() => expect(api.sent('POST', '/customer/cart/items/')).toHaveLength(1))
    expect(api.sent('POST', '/customer/cart/items/')[0].body).toEqual({ product_id: 11, variant_id: 7, quantity: 1 })
    expect(await screen.findByText('You have 1 in your cart.')).toBeInTheDocument()
  })

  it('shows a sold-out option and clears a size the new colour does not have', async () => {
    mockApi(base)
    const { user } = renderApp(`/products/${product.slug}`)

    await user.click(await screen.findByRole('radio', { name: 'Red' }))
    await user.click(screen.getByRole('radio', { name: /^L.*out of stock/ }))
    expect(screen.getByText('Red, L is sold out. Choose another option.')).toBeInTheDocument()

    await user.click(screen.getByRole('radio', { name: 'Blue' }))
    expect(screen.getByRole('radio', { name: 'M' })).not.toBeChecked()
    expect(screen.getByRole('button', { name: 'Add to cart' })).toBeInTheDocument()
  })

  it('shows the choice in the cart and flags an option that is gone', async () => {
    const problem = 'Choose an available size or colour on the product page.'
    const gone = cartLine({ status: 'OPTION_UNAVAILABLE', is_available: false, problem })
    mockApi({ ...base, 'GET /customer/cart/': { data: { cart: { ...emptyCart, items: [gone], has_issues: true } } } })
    renderApp('/cart')

    expect(await screen.findByText('Blue, M')).toBeInTheDocument()
    expect(screen.getByText(problem)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Proceed to checkout' })).toBeDisabled()
  })

  it('sends wishlist shoppers to the product page to choose', async () => {
    const item = { id: 1, product, is_available: true, created_at: '2026-01-01T00:00:00Z' }
    mockApi({ ...base, 'GET /customer/wishlist/': { data: page([item]) } })
    renderApp('/my-wishlist')

    expect(await screen.findByRole('link', { name: 'Choose options for Cotton Saree' })).toHaveAttribute(
      'href',
      '/products/cotton-saree',
    )
  })
})

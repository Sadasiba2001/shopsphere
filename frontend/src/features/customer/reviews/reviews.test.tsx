import { screen, within } from '@testing-library/react'
import { beforeEach, describe, expect, it } from 'vitest'

import { adminReview, customerOrder, managedProduct, orderItem } from '../../../test/fixtures'
import { mockApi, page } from '../../../test/mockApi'
import { renderApp, signIn, userWithRole } from '../../../test/renderApp'

const product = managedProduct({ average_rating: '4.5', review_count: 2 })
const review = adminReview()
const STATUS_PATH = `/customer/reviews/product/${product.id}/`

function mockStore(routes = {}) {
  return mockApi({
    'GET /users/me/': { data: { user: userWithRole('CUSTOMER') } },
    [`GET /products/${product.slug}/`]: { data: { product } },
    [`GET /products/${product.slug}/reviews/`]: { data: page([review]) },
    [`GET ${STATUS_PATH}`]: { data: { can_review: true, review: null } },
    ...routes,
  })
}

beforeEach(signIn)

describe('customer reviews', () => {
  it('shows the rating and reviews of a product', async () => {
    mockStore({ [`GET ${STATUS_PATH}`]: { data: { can_review: false, review: null } } })
    renderApp(`/products/${product.slug}`)

    const reviews = within(await screen.findByRole('region', { name: 'Customer reviews' }))
    expect(await reviews.findByText('Soft cotton and true colours.')).toBeInTheDocument()
    expect(reviews.getByRole('img', { name: 'Rated 4 out of 5' })).toBeInTheDocument()
    expect(screen.getByText('4.5 (2 reviews)')).toBeInTheDocument()
    expect(reviews.queryByRole('button', { name: 'Write a review' })).not.toBeInTheDocument()
  })

  it('requires a rating and posts the review', async () => {
    const api = mockStore({
      'POST /customer/reviews/': { status: 201, message: 'Review added.', data: { review } },
    })
    const { user } = renderApp(`/products/${product.slug}`)

    await user.click(await screen.findByRole('button', { name: 'Write a review' }))
    const dialog = within(screen.getByRole('dialog'))
    await user.click(dialog.getByRole('button', { name: 'Post review' }))
    expect(dialog.getByRole('alert')).toHaveTextContent('Choose a rating.')

    await user.click(dialog.getByRole('radio', { name: /4 out of 5/ }))
    await user.type(dialog.getByLabelText('Review (optional)'), 'Great fabric')
    await user.click(dialog.getByRole('button', { name: 'Post review' }))

    expect(await screen.findByText('Review added.')).toBeInTheDocument()
    expect(api.sent('POST', '/customer/reviews/')[0].body).toEqual({
      product_id: product.id,
      rating: 4,
      title: '',
      comment: 'Great fabric',
    })
  })

  it('edits and deletes an own review', async () => {
    const path = `/customer/reviews/${review.id}/`
    const api = mockStore({
      'GET /customer/reviews/': { data: page([review]) },
      [`PATCH ${path}`]: { message: 'Review updated.', data: { review } },
      [`DELETE ${path}`]: { message: 'Review deleted.' },
    })
    const { user } = renderApp('/my-reviews')

    await user.click(await screen.findByRole('button', { name: 'Edit review of Cotton Saree' }))
    await user.click(screen.getByRole('radio', { name: /2 out of 5/ }))
    await user.click(screen.getByRole('button', { name: 'Save review' }))
    expect(await screen.findByText('Review updated.')).toBeInTheDocument()
    expect(api.sent('PATCH', path)[0].body).toMatchObject({ rating: 2, title: review.title })

    await user.click(await screen.findByRole('button', { name: 'Delete review of Cotton Saree' }))
    await user.click(screen.getByRole('button', { name: 'Delete review' }))
    expect(await screen.findByText('Review deleted.')).toBeInTheDocument()
  })

  it('opens the review form from a delivered order item', async () => {
    const item = orderItem({ status: 'DELIVERED', can_cancel: false })
    const order = customerOrder({
      status: 'DELIVERED',
      is_payable: false,
      shops: [{ id: 3, name: 'Asha Textiles', items: [item] }],
    })
    mockStore({
      [`GET /customer/orders/${order.id}/`]: { data: { order } },
      [`GET /customer/orders/${order.id}/tracking/`]: { data: { tracking: { history: [] } } },
      'GET /customer/payments/': { data: page([]) },
    })
    const { user } = renderApp(`/my-orders/${order.id}`)

    await user.click(await screen.findByRole('button', { name: 'Review Cotton Saree' }))

    expect(await screen.findByRole('dialog', { name: 'Write a review' })).toBeInTheDocument()
  })
})

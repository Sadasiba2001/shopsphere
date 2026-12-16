import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import { categoryNode, managedProduct } from '../../../test/fixtures'
import { mockApi } from '../../../test/mockApi'
import { renderApp } from '../../../test/renderApp'

const sarees = categoryNode({ id: 1, name: 'Sarees' })
const books = categoryNode({ id: 2, name: 'Books' })
const saree = managedProduct({ id: 10, name: 'Silk Saree', slug: 'silk-saree', category: sarees })
const novel = managedProduct({ id: 11, name: 'Old Novel', slug: 'old-novel', category: books })

const home = {
  categories: [sarees, books],
  new_arrivals: [saree, novel],
  category_shelves: [{ category: sarees, products: [saree] }],
}

describe('home page', () => {
  it('renders every section from a single catalogue request', async () => {
    const api = mockApi({
      'GET /categories/': { data: { categories: [sarees, books] } },
      'GET /catalog/home/': { data: home },
    })
    renderApp('/')

    const arrivals = within(await screen.findByRole('list', { name: 'New arrivals' }))
    expect(arrivals.getByText('Silk Saree')).toBeInTheDocument()
    expect(arrivals.getByText('Old Novel')).toBeInTheDocument()
    expect(within(screen.getByRole('list', { name: 'Sarees' })).getByText('Silk Saree')).toBeInTheDocument()
    expect(screen.queryByRole('list', { name: 'Books' })).not.toBeInTheDocument()
    const categories = within(screen.getByRole('region', { name: 'Shop by category' }))
    expect(categories.getByRole('link', { name: 'Books' })).toHaveAttribute('href', '/categories/books')

    expect(api.sent('GET', '/catalog/home/')).toHaveLength(1)
    expect(api.sent('GET', '/products/')).toHaveLength(0)
  })

  it('loads first-row images eagerly and the rest lazily', async () => {
    const products = Array.from({ length: 6 }, (_, index) =>
      managedProduct({ id: 20 + index, name: `Item ${index}`, slug: `item-${index}`, main_thumbnail: `/t/${index}.webp` }),
    )
    mockApi({ 'GET /catalog/home/': { data: { ...home, new_arrivals: products, category_shelves: [] } } })
    renderApp('/')

    const list = await screen.findByRole('list', { name: 'New arrivals' })
    const images = Array.from(list.querySelectorAll('img'))
    expect(images.map((image) => image.getAttribute('loading'))).toEqual([
      'eager',
      'eager',
      'eager',
      'eager',
      'lazy',
      'lazy',
    ])
  })

  it('shows one error with a retry when the catalogue cannot load', async () => {
    let calls = 0
    mockApi({
      'GET /catalog/home/': () => {
        calls += 1
        return calls === 1 ? { status: 500, message: 'Server error' } : { data: home }
      },
    })
    const { user } = renderApp('/')

    const retry = await screen.findByRole('button', { name: 'Try again' })
    expect(screen.getAllByRole('button', { name: 'Try again' })).toHaveLength(1)
    await user.click(retry)

    await waitFor(() => expect(screen.getByRole('list', { name: 'New arrivals' })).toHaveTextContent('Silk Saree'))
  })
})

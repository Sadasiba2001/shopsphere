import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import { categoryNode, managedProduct } from '../../../test/fixtures'
import { mockApi, page } from '../../../test/mockApi'
import { renderApp } from '../../../test/renderApp'

const men = categoryNode({ id: 1, name: 'Men', is_leaf: false })
const clothing = categoryNode({ id: 2, name: 'Clothing', is_leaf: false }, men)
const shirts = categoryNode({ id: 3, name: 'Shirts' }, clothing)
const sarees = categoryNode({ id: 4, name: 'Sarees' })
const shirt = managedProduct({ name: 'Oxford Shirt', slug: 'oxford-shirt', category: shirts })

const base = {
  'GET /categories/': { data: { categories: [men, clothing, shirts, sarees] } },
  'GET /products/': { data: page([shirt]) },
  'GET /categories/men/products/': { data: page([shirt]) },
  'GET /categories/clothing/products/': { data: page([shirt]) },
  'GET /categories/shirts/products/': { data: page([]) },
  'GET /catalog/home/': { data: { categories: [men, sarees], new_arrivals: [shirt], category_shelves: [] } },
}

describe('category browsing', () => {
  it('goes from a main category to its subcategories', async () => {
    mockApi(base)
    const { user } = renderApp('/')

    const section = within(await screen.findByRole('region', { name: 'Shop by category' }))
    expect(await section.findByRole('link', { name: 'Men' })).toHaveAttribute('href', '/categories/men')
    expect(section.queryByRole('link', { name: 'Clothing' })).not.toBeInTheDocument()
    await user.click(section.getByRole('link', { name: 'Men' }))

    const children = within(await screen.findByRole('navigation', { name: 'Subcategories of Men' }))
    await user.click(children.getByRole('link', { name: 'Clothing' }))
    await screen.findByRole('navigation', { name: 'Subcategories of Clothing' })
    expect(await screen.findByText('Oxford Shirt')).toBeInTheDocument()
  })

  it('opens a category URL directly with breadcrumbs and filters', async () => {
    const api = mockApi(base)
    const { user } = renderApp('/categories/clothing?ordering=price&min_price=100')

    expect(await screen.findByRole('heading', { level: 1, name: 'Clothing' })).toBeInTheDocument()
    const breadcrumbs = within(screen.getByRole('navigation', { name: 'Breadcrumb' }))
    expect(breadcrumbs.getByRole('link', { name: 'Men' })).toHaveAttribute('href', '/categories/men')
    await screen.findByText('Oxford Shirt')
    const [request] = api.sent('GET', '/categories/clothing/products/')
    expect(request.query.get('ordering')).toBe('price')
    expect(request.query.get('min_price')).toBe('100')

    await user.type(screen.getByLabelText('Search'), 'oxford')
    await user.click(screen.getByRole('button', { name: 'Apply filters' }))
    await waitFor(() => {
      const last = api.sent('GET', '/categories/clothing/products/').at(-1)
      expect(last?.query.get('search')).toBe('oxford')
      expect(last?.query.get('ordering')).toBe('price')
    })
  })

  it('explains empty and unavailable categories', async () => {
    mockApi(base)
    const { unmount } = renderApp('/categories/shirts')
    expect(await screen.findByText('No products in this category yet')).toBeInTheDocument()
    unmount()

    renderApp('/categories/hidden')
    expect(await screen.findByText('Category not found')).toBeInTheDocument()
  })

  it('keeps older category links working and preselects the filter', async () => {
    const api = mockApi(base)
    renderApp('/products?category=2')

    expect(await screen.findByRole('heading', { level: 1, name: 'Clothing' })).toBeInTheDocument()
    expect(screen.getByLabelText('Category')).toHaveValue('2')
    expect(api.sent('GET', '/products/').at(-1)?.query.get('category')).toBe('2')
  })

  it('shows the full path on the product page', async () => {
    mockApi({ ...base, 'GET /products/oxford-shirt/': { data: { product: shirt } } })
    renderApp('/products/oxford-shirt')

    const breadcrumbs = within(await screen.findByRole('navigation', { name: 'Breadcrumb' }))
    const links = await breadcrumbs.findAllByRole('link')
    expect(links.map((link) => link.textContent)).toEqual(['Home', 'Products', 'Men', 'Clothing', 'Shirts'])
  })

  it('shows products without a category', async () => {
    const unassigned = { ...shirt, category: null }
    mockApi({
      ...base,
      'GET /products/': { data: page([unassigned]) },
      'GET /products/oxford-shirt/': { data: { product: unassigned } },
    })
    const { user } = renderApp('/products')
    await user.click(await screen.findByRole('link', { name: 'Oxford Shirt' }))

    expect(await screen.findByRole('heading', { level: 1, name: 'Oxford Shirt' })).toBeInTheDocument()
    const breadcrumbs = within(screen.getByRole('navigation', { name: 'Breadcrumb' }))
    expect(breadcrumbs.getAllByRole('link').map((link) => link.textContent)).toEqual(['Home', 'Products'])
  })
})

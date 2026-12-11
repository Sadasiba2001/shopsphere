import { screen, waitFor, within } from '@testing-library/react'
import { beforeEach, describe, expect, it } from 'vitest'

import { adminCategory, managedProduct } from '../../../test/fixtures'
import { mockApi, page } from '../../../test/mockApi'
import { renderApp, signIn, userWithRole } from '../../../test/renderApp'

const men = adminCategory({ id: 1, name: 'Men', is_leaf: false, child_count: 1, product_count: 2 })
const clothing = adminCategory({ id: 2, name: 'Clothing', is_leaf: false, child_count: 2, product_count: 2 }, men)
const shirts = adminCategory({ id: 3, name: 'Shirts', product_count: 2, available_product_count: 1 }, clothing)
const trousers = adminCategory({ id: 4, name: 'Trousers', is_active: false, is_visible: false }, clothing)
const sarees = adminCategory({ id: 5, name: 'Sarees', product_count: 1, available_product_count: 1 })
const toys = adminCategory({ id: 6, name: 'Toys' })
const categories = [men, clothing, shirts, trousers, sarees, toys]

const base = {
  'GET /users/me/': { data: { user: userWithRole('ADMIN') } },
  'GET /categories/admin/tree/': { data: { categories } },
}

beforeEach(signIn)

function optionNames(select: HTMLElement) {
  return within(select)
    .getAllByRole('option')
    .map((option) => option.textContent)
}

async function openAction(user: ReturnType<typeof renderApp>['user'], category: string, action: string) {
  await user.click(await screen.findByRole('button', { name: `Actions for ${category}` }))
  await user.click(screen.getByRole('menuitem', { name: action }))
}

describe('category list', () => {
  it('expands and collapses the hierarchy', async () => {
    mockApi(base)
    const { user } = renderApp('/admin/categories')

    await user.click(await screen.findByRole('button', { name: 'Expand Men' }))
    expect(screen.getByRole('link', { name: 'Clothing' })).toBeInTheDocument()
    expect(screen.queryByRole('link', { name: 'Shirts' })).not.toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: 'Expand all' }))
    expect(screen.getByRole('link', { name: 'Shirts' })).toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: 'Collapse Men' }))
    expect(screen.queryByRole('link', { name: 'Clothing' })).not.toBeInTheDocument()
    expect(screen.queryByRole('link', { name: 'Shirts' })).not.toBeInTheDocument()
  })

  it('shows matches together with their parents', async () => {
    mockApi(base)
    const { user } = renderApp('/admin/categories')

    await user.type(await screen.findByLabelText('Search'), 'shirt')
    await user.click(screen.getByRole('button', { name: 'Apply filters' }))

    expect(await screen.findByRole('link', { name: 'Shirts' })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Men' })).toBeInTheDocument()
    expect(screen.queryByRole('link', { name: 'Trousers' })).not.toBeInTheDocument()
    expect(screen.queryByRole('link', { name: 'Toys' })).not.toBeInTheDocument()
  })

  it('filters by status and level', async () => {
    mockApi(base)
    const { user } = renderApp('/admin/categories?level=1')

    expect(await screen.findByRole('link', { name: 'Toys' })).toBeInTheDocument()
    expect(screen.queryByRole('link', { name: 'Clothing' })).not.toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Clear filters' }))
    await user.click(screen.getByRole('tab', { name: 'Inactive' }))

    expect(await screen.findByRole('link', { name: 'Trousers' })).toBeInTheDocument()
    expect(screen.queryByRole('link', { name: 'Shirts' })).not.toBeInTheDocument()
  })
})

describe('category form', () => {
  it('previews the position and creates a third level category', async () => {
    const created = adminCategory({ id: 9, name: 'Formal Shoes', slug: 'formal-shoes' }, clothing)
    const api = mockApi({
      ...base,
      'POST /categories/admin/': { status: 201, message: 'Category created successfully.', data: { category: created } },
    })
    const { user } = renderApp('/admin/categories')
    await user.click(await screen.findByRole('button', { name: 'New category' }))
    const dialog = within(screen.getByRole('dialog'))
    const parentSelect = await dialog.findByLabelText('Parent category')
    await waitFor(() => expect(parentSelect).toBeEnabled())

    expect(optionNames(parentSelect)).toEqual([
      'None (main category)',
      'Men',
      'Men › Clothing',
      'Sarees — has products',
      'Toys',
    ])
    expect(dialog.getByRole('option', { name: 'Sarees — has products' })).toBeDisabled()

    await user.type(dialog.getByLabelText('Name'), 'Formal Shoes')
    await user.selectOptions(parentSelect, 'Men › Clothing')
    const preview = within(dialog.getByLabelText('Hierarchy preview'))
    expect(preview.getByText('Men › Clothing › Formal Shoes')).toBeInTheDocument()
    expect(preview.getByText('Third level')).toBeInTheDocument()
    expect(preview.getByText('formal-shoes')).toBeInTheDocument()
    await user.click(dialog.getByRole('button', { name: 'Create category' }))

    expect(await screen.findByText('Category created successfully.')).toBeInTheDocument()
    expect(api.sent('POST', '/categories/admin/')[0].body).toEqual({
      name: 'Formal Shoes',
      description: '',
      is_active: true,
      parent: 2,
    })
  })

  it('offers only valid parents and shows why a move was refused', async () => {
    const message = "Toys can't have subcategories while it has products."
    const api = mockApi({
      ...base,
      'PATCH /categories/admin/2/': { status: 409, message, errors: { parent: [message] } },
    })
    const { user } = renderApp('/admin/categories')
    await user.click(await screen.findByRole('button', { name: 'Expand Men' }))
    await openAction(user, 'Clothing', 'Edit')
    const dialog = within(screen.getByRole('dialog'))
    const parentSelect = dialog.getByLabelText('Parent category')
    await waitFor(() => expect(parentSelect).toHaveValue('1'))

    expect(optionNames(parentSelect)).toEqual(['None (main category)', 'Men', 'Sarees — has products', 'Toys'])
    await user.selectOptions(parentSelect, 'Toys')
    await user.click(dialog.getByRole('button', { name: 'Save changes' }))

    expect(await dialog.findAllByText(message)).toHaveLength(2)
    expect(api.sent('PATCH', '/categories/admin/2/')[0].body).toEqual({ parent: 6 })
  })

  it('starts a subcategory under the chosen parent', async () => {
    mockApi(base)
    const { user } = renderApp('/admin/categories')
    await openAction(user, 'Toys', 'Add subcategory')

    await waitFor(() => expect(screen.getByLabelText('Parent category')).toHaveValue('6'))
  })
})

describe('category deletion', () => {
  it('explains why a category is kept and offers deactivation', async () => {
    const reason = 'It has 1 subcategory. Delete or move them first.'
    const api = mockApi({
      ...base,
      'GET /categories/admin/1/': { data: { category: { ...men, deletion_blockers: [reason] } } },
      'PATCH /categories/admin/1/': {
        message: 'Category updated successfully.',
        data: { category: { ...men, is_active: false } },
      },
    })
    const { user } = renderApp('/admin/categories')
    await openAction(user, 'Men', 'Delete')

    expect(await screen.findByText(reason)).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Delete category' })).not.toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Deactivate instead' }))
    expect(screen.getByText(/all of its subcategories/)).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Deactivate category' }))

    expect(await screen.findByText('Category updated successfully.')).toBeInTheDocument()
    expect(api.sent('PATCH', '/categories/admin/1/')[0].body).toEqual({ is_active: false })
  })

  it('deletes an unused category after confirmation', async () => {
    const api = mockApi({
      ...base,
      'GET /categories/admin/6/': { data: { category: toys } },
      'DELETE /categories/admin/6/': { message: 'Category deleted successfully.' },
    })
    const { user } = renderApp('/admin/categories')
    await openAction(user, 'Toys', 'Delete')
    await user.click(await screen.findByRole('button', { name: 'Delete category' }))

    expect(await screen.findByText('Category deleted successfully.')).toBeInTheDocument()
    expect(api.sent('DELETE', '/categories/admin/6/')).toHaveLength(1)
  })
})

describe('moving products', () => {
  const movePath = '/categories/admin/5/move-products/'

  it('moves every product of a category to another leaf', async () => {
    const api = mockApi({
      ...base,
      'GET /categories/admin/5/': { data: { category: sarees } },
      'GET /categories/admin/': { data: page([]) },
      'GET /products/admin/': { data: page([managedProduct()]) },
      [`POST ${movePath}`]: { message: '1 product moved successfully.', data: { moved: 1 } },
    })
    const { user } = renderApp('/admin/categories/5')
    expect(await screen.findByText(/Move the products below/)).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Add subcategory' })).not.toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Move products' }))
    const dialog = within(screen.getByRole('dialog'))
    await dialog.findByRole('option', { name: 'Toys' })

    expect(optionNames(dialog.getByLabelText('New category'))).toEqual([
      'Choose a category',
      'Men › Clothing › Shirts',
      'Toys',
    ])
    await user.click(dialog.getByRole('button', { name: 'Move products' }))
    expect(dialog.getByText('Choose a category.')).toBeInTheDocument()
    await user.selectOptions(dialog.getByLabelText('New category'), 'Toys')
    await user.click(dialog.getByRole('button', { name: 'Move products' }))

    expect(await screen.findByText('1 product moved successfully.')).toBeInTheDocument()
    expect(api.sent('POST', movePath)[0].body).toEqual({ category: 6 })
  })

  it('changes the category of a single product', async () => {
    const product = managedProduct({ category: sarees })
    const api = mockApi({
      ...base,
      [`GET /products/admin/${product.id}/`]: { data: { product } },
      [`POST ${movePath}`]: { message: '1 product moved successfully.', data: { moved: 1 } },
    })
    const { user } = renderApp(`/admin/products/${product.id}`)
    await user.click(await screen.findByRole('button', { name: 'Change category' }))
    const dialog = within(screen.getByRole('dialog'))
    await dialog.findByRole('option', { name: 'Toys' })
    await user.selectOptions(dialog.getByLabelText('New category'), 'Toys')
    await user.click(dialog.getByRole('button', { name: 'Change category' }))

    expect(await screen.findByText('1 product moved successfully.')).toBeInTheDocument()
    expect(api.sent('POST', movePath)[0].body).toEqual({ category: 6, products: [product.id] })
  })
})

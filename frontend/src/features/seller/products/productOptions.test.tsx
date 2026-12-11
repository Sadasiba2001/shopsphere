import { screen, waitFor, within } from '@testing-library/react'
import { beforeEach, describe, expect, it } from 'vitest'

import { approvedShop, categoryNode, managedProduct, productImage, productOption } from '../../../test/fixtures'
import { mockApi, page } from '../../../test/mockApi'
import { renderApp, signIn, userWithRole } from '../../../test/renderApp'

const sarees = categoryNode({ id: 1, name: 'Sarees' })
const product = managedProduct({ images: [productImage({ id: 1, is_primary: true })], available_quantity: 10 })
const redMedium = productOption({ id: 5, size: 'M', color: 'Red', available_quantity: 4 })
const productWithOptions = { ...product, has_options: true, variants: [redMedium], available_quantity: 4 }

const PRODUCT_PATH = `/products/my/${product.id}/`
const VARIANTS_PATH = `${PRODUCT_PATH}variants/`

const base = {
  'GET /users/me/': { data: { user: userWithRole('SELLER') } },
  'GET /shops/me/': { data: { shop: approvedShop() } },
  'GET /categories/': { data: { categories: [sarees] } },
  'GET /products/option-choices/': {
    data: {
      size_groups: [
        { name: 'Clothing', sizes: ['S', 'M', 'L'] },
        { name: 'Waist (inches)', sizes: ['30', '32'] },
      ],
      colors: [
        { name: 'Red', swatch: '#dc2626' },
        { name: 'Blue', swatch: '#2563eb' },
      ],
    },
  },
}

beforeEach(signIn)

describe('creating a product with options', () => {
  it('sends the stock for each chosen size and colour', async () => {
    const api = mockApi({
      ...base,
      'GET /products/my/': { data: page([]) },
      'POST /products/': { status: 201, data: { product: productWithOptions } },
      [`GET ${PRODUCT_PATH}`]: { data: { product: productWithOptions } },
    })
    const { user } = renderApp('/seller/products/new')

    await user.type(await screen.findByLabelText('Product name'), 'Cotton Saree')
    await user.selectOptions(screen.getByLabelText('Category'), '1')
    await user.type(screen.getByLabelText('SKU'), 'CS-001')
    await user.type(screen.getByLabelText('Price (₹)'), '1500')
    await user.click(screen.getByLabelText('This product comes in different sizes or colours'))
    expect(screen.queryByLabelText('Starting stock')).not.toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: 'Create product' }))
    expect(await screen.findByText('Choose at least one new size or colour.')).toBeInTheDocument()

    await user.click(screen.getByRole('checkbox', { name: 'M' }))
    await user.click(screen.getByRole('checkbox', { name: 'S' }))
    await user.click(screen.getByRole('checkbox', { name: 'Red' }))
    const stock = screen.getByLabelText('Stock for Red, S')
    await user.clear(stock)
    await user.type(stock, '7')
    await user.click(screen.getByRole('button', { name: 'Leave out Red, M' }))
    await user.click(screen.getByRole('button', { name: 'Create product' }))

    await waitFor(() => expect(api.sent('POST', '/products/')).toHaveLength(1))
    const body = api.sent('POST', '/products/')[0].body as Record<string, unknown>
    expect(body.options).toEqual([{ size: 'S', color: 'Red', initial_quantity: 7 }])
    expect(body).not.toHaveProperty('initial_quantity')
  })
})

describe('options of an existing product', () => {
  it('warns that the current stock is replaced and adds options', async () => {
    const api = mockApi({
      ...base,
      [`GET ${PRODUCT_PATH}`]: { data: { product } },
      [`POST ${VARIANTS_PATH}`]: { status: 201, message: 'Options added.', data: { product: productWithOptions } },
    })
    const { user } = renderApp(`/seller/products/${product.id}`)

    await user.click(await screen.findByRole('button', { name: 'Add options' }))
    const dialog = within(await screen.findByRole('dialog'))
    expect(await dialog.findByText('The current stock of 10 will be set to 0')).toBeInTheDocument()
    await user.click(await dialog.findByRole('checkbox', { name: 'M' }))
    await user.click(dialog.getByRole('checkbox', { name: 'Red' }))
    await user.type(dialog.getByLabelText('Stock for Red, M'), '4')
    await user.click(dialog.getByRole('button', { name: 'Save options' }))

    expect(await screen.findByText('Options added.')).toBeInTheDocument()
    expect(api.sent('POST', VARIANTS_PATH)[0].body).toEqual({
      options: [{ size: 'M', color: 'Red', initial_quantity: 4 }],
    })
    expect(screen.getByRole('link', { name: 'Red, M' })).toHaveAttribute('href', '/seller/inventory/11/options/5')
    expect(screen.queryByRole('link', { name: 'Manage stock' })).not.toBeInTheDocument()
  })

  it('turns off and removes an option', async () => {
    const turnedOff = { ...productWithOptions, has_options: false, variants: [{ ...redMedium, is_active: false }] }
    const api = mockApi({
      ...base,
      [`GET ${PRODUCT_PATH}`]: { data: { product: productWithOptions } },
      [`POST ${VARIANTS_PATH}5/deactivate/`]: { message: 'Option turned off.', data: { product: turnedOff } },
      [`DELETE ${VARIANTS_PATH}5/`]: { message: 'Option removed.', data: { product } },
    })
    const { user } = renderApp(`/seller/products/${product.id}`)

    await user.click(await screen.findByRole('button', { name: 'Turn off Red, M' }))
    expect(await screen.findByText('Turned off')).toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: 'Remove Red, M' }))
    await user.click(await screen.findByRole('button', { name: 'Remove option' }))
    expect(await screen.findByText('Option removed.')).toBeInTheDocument()
    expect(api.sent('DELETE', `${VARIANTS_PATH}5/`)).toHaveLength(1)
  })

  it('links a photo to a colour', async () => {
    const api = mockApi({
      ...base,
      [`GET ${PRODUCT_PATH}`]: { data: { product: productWithOptions } },
      [`PATCH ${PRODUCT_PATH}images/1/`]: { data: { image: productImage({ id: 1, color: 'Red' }) } },
    })
    const { user } = renderApp(`/seller/products/${product.id}`)

    await user.selectOptions(await screen.findByLabelText('Shows colour'), 'Red')

    expect(await screen.findByText('Image colour saved.')).toBeInTheDocument()
    expect(api.sent('PATCH', `${PRODUCT_PATH}images/1/`)[0].body).toEqual({ color: 'Red' })
  })

  it('updates the stock of one option', async () => {
    const inventory = {
      product: { id: 11, name: 'Cotton Saree', slug: 'cotton-saree', sku: 'CS-001', is_active: true },
      variant: { id: 5, size: 'M', color: 'Red', label: 'Red, M', is_active: true },
      available_quantity: 4,
      low_stock_threshold: 5,
      in_stock: true,
      is_low_stock: true,
      updated_at: '2026-01-01T00:00:00Z',
    }
    const api = mockApi({
      ...base,
      'GET /inventory/my/11/variants/5/': { data: { inventory } },
      'GET /inventory/my/11/variants/5/movements/': { data: page([]) },
      'POST /inventory/my/11/variants/5/stock-in/': {
        message: 'Stock added.',
        data: { inventory: { ...inventory, available_quantity: 9 }, movement: {} },
      },
    })
    const { user } = renderApp('/seller/inventory/11/options/5')

    expect(await screen.findByText('SKU CS-001 · Red, M')).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Update stock' }))
    const dialog = within(await screen.findByRole('dialog'))
    await user.type(dialog.getByLabelText('Quantity to add'), '5')
    await user.click(dialog.getByRole('button', { name: 'Add stock' }))

    expect(await screen.findByText('Stock added. Stock is now 9.')).toBeInTheDocument()
    expect(api.sent('POST', '/inventory/my/11/variants/5/stock-in/')).toHaveLength(1)
  })
})

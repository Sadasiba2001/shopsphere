import { screen, waitFor, within } from '@testing-library/react'
import { useEffect } from 'react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { approvedShop, categoryNode, managedProduct, productImage } from '../../../test/fixtures'
import { mockApi, page } from '../../../test/mockApi'
import { renderApp, signIn, userWithRole } from '../../../test/renderApp'
import type { ManagedProduct } from '../../../types'
import { cropToSquare, readImageSource, type CropArea } from '../../../utils/cropImage'

const CROP_AREA: CropArea = { x: 300, y: 0, width: 1200, height: 1200 }

vi.mock('react-easy-crop', () => ({
  default: function CropperStub({ onCropAreaChange }: { onCropAreaChange: (area: CropArea, pixels: CropArea) => void }) {
    useEffect(() => onCropAreaChange(CROP_AREA, CROP_AREA), [onCropAreaChange])
    return null
  },
}))
vi.mock('../../../utils/cropImage', async (importOriginal) => ({
  ...(await importOriginal<typeof import('../../../utils/cropImage')>()),
  readImageSource: vi.fn(),
  cropToSquare: vi.fn(),
}))

const front = productImage({ id: 1, is_primary: true, alt_text: 'Front view' })
const back = productImage({ id: 2, alt_text: 'Back view', width: 640, height: 480 })
const product = managedProduct({ images: [front, back] })
const archived: ManagedProduct = { ...product, is_active: false, archived_at: '2026-02-01T10:00:00Z' }

const base = {
  'GET /users/me/': { data: { user: userWithRole('SELLER') } },
  'GET /shops/me/': { data: { shop: approvedShop() } },
  'GET /categories/': { data: { categories: [] } },
}
const PRODUCT_PATH = `/products/my/${product.id}/`
const IMAGES_PATH = `${PRODUCT_PATH}images/`

function imageFile(name = 'photo.png', size = 2048) {
  return new File([new Uint8Array(size)], name, { type: 'image/png' })
}

const croppedFile = new File(['cropped'], 'photo.webp', { type: 'image/webp' })

function sourceOf(width: number, height: number) {
  vi.mocked(readImageSource).mockResolvedValue({ url: 'data:,', name: 'photo.png', type: 'image/png', width, height })
}

beforeEach(() => {
  signIn()
  sourceOf(1800, 1200)
  vi.mocked(cropToSquare).mockReset().mockResolvedValue({ file: croppedFile, url: 'data:,', side: 1200 })
})

describe('product images', () => {
  it('shows dimensions and changes the main image', async () => {
    const api = mockApi({
      ...base,
      [`GET ${PRODUCT_PATH}`]: { data: { product } },
      [`PATCH ${IMAGES_PATH}2/`]: { data: { image: { ...back, is_primary: true } } },
    })
    const { user } = renderApp(`/seller/products/${product.id}`)

    expect(await screen.findByText('640 × 480 px')).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Set as main' }))

    expect(await screen.findByText('Main image changed.')).toBeInTheDocument()
    expect(api.sent('PATCH', `${IMAGES_PATH}2/`)[0].body).toEqual({ is_primary: true })
  })

  it('rejects unsupported and oversized files before uploading', async () => {
    const api = mockApi({ ...base, [`GET ${PRODUCT_PATH}`]: { data: { product } } })
    const { user } = renderApp(`/seller/products/${product.id}`)
    const form = within(await screen.findByRole('form', { name: 'Add an image' }))
    const input = form.getByLabelText('Image file')

    await user.click(form.getByRole('button', { name: 'Upload image' }))
    expect(form.getByRole('alert')).toHaveTextContent('Choose an image')

    await user.upload(input, imageFile('big.png', 5 * 1024 * 1024 + 1))
    expect(form.getByRole('alert')).toHaveTextContent('5 MB or smaller')

    await user.click(form.getByRole('button', { name: 'Upload image' }))
    expect(api.sent('POST', IMAGES_PATH)).toHaveLength(0)
  })

  it('shows the guidelines and rejects unusable photos', async () => {
    mockApi({ ...base, [`GET ${PRODUCT_PATH}`]: { data: { product } } })
    const { user } = renderApp(`/seller/products/${product.id}`)
    const form = within(await screen.findByRole('form', { name: 'Add an image' }))
    const input = form.getByLabelText('Image file')

    expect(form.getAllByRole('listitem').map((item) => item.textContent)).toEqual([
      'Recommended size: 1200 × 1200 px',
      'Aspect ratio: 1:1',
      'Maximum file size: 5 MB',
      'Formats: JPG, JPEG, PNG, WebP',
    ])

    sourceOf(1800, 599)
    await user.upload(input, imageFile())
    expect(await form.findByRole('alert')).toHaveTextContent('at least 600 × 600 px. This one is 1800 × 599 px.')

    vi.mocked(readImageSource).mockRejectedValue(new Error('broken'))
    await user.upload(input, imageFile())
    expect(await form.findByText(/couldn't be opened/)).toBeInTheDocument()
    expect(form.queryByRole('group', { name: 'Crop image' })).not.toBeInTheDocument()
  })

  it('requires the crop to be applied and lets the seller cancel or adjust it', async () => {
    const api = mockApi({ ...base, [`GET ${PRODUCT_PATH}`]: { data: { product } } })
    const { user } = renderApp(`/seller/products/${product.id}`)
    const form = within(await screen.findByRole('form', { name: 'Add an image' }))
    const input = form.getByLabelText<HTMLInputElement>('Image file')

    await user.upload(input, imageFile())
    await form.findByRole('group', { name: 'Crop image' })
    await user.click(form.getByRole('button', { name: 'Upload image' }))
    expect(form.getByRole('alert')).toHaveTextContent('Apply or cancel the crop first.')

    await user.click(form.getByRole('button', { name: 'Cancel crop' }))
    expect(form.queryByRole('group', { name: 'Crop image' })).not.toBeInTheDocument()
    expect(input.files).toHaveLength(0)

    await user.upload(input, imageFile())
    await user.click(await form.findByRole('button', { name: 'Apply crop' }))
    await user.click(await form.findByRole('button', { name: 'Adjust crop' }))
    await user.click(form.getByRole('button', { name: 'Cancel crop' }))
    expect(form.getByAltText('Preview of the cropped image')).toBeInTheDocument()
    expect(api.sent('POST', IMAGES_PATH)).toHaveLength(0)
  })

  it('crops and uploads a valid file, then shows server errors', async () => {
    let rejected = true
    const api = mockApi({
      ...base,
      [`GET ${PRODUCT_PATH}`]: { data: { product } },
      [`POST ${IMAGES_PATH}`]: () =>
        rejected
          ? { status: 400, message: 'Damaged', errors: { image: ['The file is damaged.'] } }
          : { status: 201, message: 'Image uploaded successfully.', data: { image: back } },
    })
    const { user } = renderApp(`/seller/products/${product.id}`)
    const form = within(await screen.findByRole('form', { name: 'Add an image' }))

    await user.upload(form.getByLabelText('Image file'), imageFile())
    await user.click(await form.findByRole('button', { name: 'Apply crop' }))
    expect(await form.findByAltText('Preview of the cropped image')).toBeInTheDocument()
    expect(form.getByText('1200 × 1200 px')).toBeInTheDocument()
    expect(vi.mocked(cropToSquare).mock.calls[0][1]).toEqual(CROP_AREA)
    await user.click(form.getByRole('button', { name: 'Upload image' }))
    expect(await form.findByText('The file is damaged.')).toBeInTheDocument()

    rejected = false
    await user.click(form.getByRole('button', { name: 'Upload image' }))
    expect(await screen.findByText('Image uploaded successfully.')).toBeInTheDocument()
    expect((api.sent('POST', IMAGES_PATH)[1].body as FormData).get('image')).toHaveProperty('name', 'photo.webp')
  })

  it('replaces an image', async () => {
    const api = mockApi({
      ...base,
      [`GET ${PRODUCT_PATH}`]: { data: { product } },
      [`POST ${IMAGES_PATH}1/replace/`]: { message: 'Image replaced successfully.', data: { image: front } },
    })
    const { user } = renderApp(`/seller/products/${product.id}`)

    await user.click((await screen.findAllByRole('button', { name: 'Replace' }))[0])
    const dialog = within(screen.getByRole('dialog'))
    await user.upload(dialog.getByLabelText('Image file'), imageFile())
    await user.click(await dialog.findByRole('button', { name: 'Apply crop' }))
    await dialog.findByAltText('Preview of the cropped image')
    await user.click(dialog.getByRole('button', { name: 'Replace image' }))

    expect(await screen.findByText('Image replaced successfully.')).toBeInTheDocument()
    expect(api.sent('POST', `${IMAGES_PATH}1/replace/`)).toHaveLength(1)
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
  })
})

describe('product category', () => {
  const men = categoryNode({ id: 5, name: 'Men', is_leaf: false })
  const shirts = categoryNode({ id: 6, name: 'Shirts' }, men)
  const trousers = categoryNode({ id: 7, name: 'Trousers' }, men)

  it('asks for categories that accept products and shows their full path', async () => {
    const api = mockApi({ ...base, 'GET /categories/': { data: { categories: [shirts, trousers] } } })
    renderApp('/seller/products/new')

    const options = within(await screen.findByRole('group', { name: 'Men' })).getAllByRole('option')
    expect(options.map((option) => option.textContent)).toEqual(['Men › Shirts', 'Men › Trousers'])
    expect(api.sent('GET', '/categories/')[0].query.get('is_leaf')).toBe('true')
  })

  it('explains when no category is available', async () => {
    mockApi(base)
    renderApp('/seller/products/new')

    expect(await screen.findByText('No categories are available yet.')).toBeInTheDocument()
  })

  it('saves a product without a category and lets the seller choose a new one', async () => {
    const unassigned = { ...product, category: null }
    const api = mockApi({
      ...base,
      'GET /categories/': { data: { categories: [trousers] } },
      [`GET ${PRODUCT_PATH}`]: { data: { product: unassigned } },
      [`PATCH ${PRODUCT_PATH}`]: { message: 'Product updated.', data: { product: unassigned } },
    })
    const { user } = renderApp(`/seller/products/${product.id}`)
    expect(await screen.findByText('Unassigned')).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Edit details' }))
    expect(await screen.findByText(/category was deleted/)).toBeInTheDocument()
    await user.clear(screen.getByLabelText('Brand'))
    await user.type(screen.getByLabelText('Brand'), 'New')
    await user.click(screen.getByRole('button', { name: 'Save changes' }))
    await waitFor(() => expect(api.sent('PATCH', PRODUCT_PATH)).toHaveLength(1))
    expect(api.sent('PATCH', PRODUCT_PATH)[0].body).toEqual({ brand: 'New' })

    await user.click(await screen.findByRole('button', { name: 'Edit details' }))
    await screen.findByRole('option', { name: 'Men › Trousers' })
    await user.selectOptions(screen.getByLabelText('Category'), 'Men › Trousers')
    await user.click(screen.getByRole('button', { name: 'Save changes' }))
    await waitFor(() => expect(api.sent('PATCH', PRODUCT_PATH)).toHaveLength(2))
    expect(api.sent('PATCH', PRODUCT_PATH)[1].body).toEqual({ category: trousers.id })
  })

  it('keeps a hidden current category while other details are saved', async () => {
    const hidden = { ...product, category: shirts }
    const api = mockApi({
      ...base,
      'GET /categories/': { data: { categories: [trousers] } },
      [`GET ${PRODUCT_PATH}`]: { data: { product: hidden } },
      [`PATCH ${PRODUCT_PATH}`]: { message: 'Product updated.', data: { product: { ...hidden, brand: 'New' } } },
    })
    const { user } = renderApp(`/seller/products/${product.id}`)
    await user.click(await screen.findByRole('button', { name: 'Edit details' }))
    expect(await screen.findByRole('option', { name: 'Men › Shirts (inactive)' })).toBeDisabled()
    await user.clear(screen.getByLabelText('Brand'))
    await user.type(screen.getByLabelText('Brand'), 'New')
    await user.click(screen.getByRole('button', { name: 'Save changes' }))

    await waitFor(() => expect(api.sent('PATCH', PRODUCT_PATH)).toHaveLength(1))
    expect(api.sent('PATCH', PRODUCT_PATH)[0].body).toEqual({ brand: 'New' })
  })
})

describe('product creation', () => {
  const category = categoryNode({ id: 7, name: 'Sarees' })

  async function createWithImage(imageReply: { status: number; message?: string; errors?: Record<string, string[]>; data?: unknown }) {
    const api = mockApi({
      ...base,
      'GET /categories/': { data: { categories: [category] } },
      'POST /products/': { status: 201, message: 'Product created.', data: { product } },
      [`POST ${IMAGES_PATH}`]: imageReply,
      [`GET ${PRODUCT_PATH}`]: { data: { product } },
    })
    const { user } = renderApp('/seller/products/new')
    await user.type(await screen.findByLabelText('Product name'), 'Cotton Saree')
    await user.selectOptions(await screen.findByLabelText('Category'), await screen.findByRole('option', { name: 'Sarees' }))
    await user.type(screen.getByLabelText('SKU'), 'CS-1')
    await user.type(screen.getByLabelText('Price (₹)'), '999')
    await user.upload(screen.getByLabelText('Image file (optional)'), imageFile())
    await screen.findByRole('group', { name: 'Crop image' })
    await user.click(screen.getByRole('button', { name: 'Create product' }))
    expect(screen.getByText('Apply or cancel the crop first.')).toBeInTheDocument()
    expect(api.sent('POST', '/products/')).toHaveLength(0)
    await user.click(screen.getByRole('button', { name: 'Apply crop' }))
    await screen.findByAltText('Preview of the cropped image')
    await user.click(screen.getByRole('button', { name: 'Create product' }))
    return api
  }

  it('uploads the cropped main image after creating the product', async () => {
    const api = await createWithImage({ status: 201, data: { image: front } })

    expect(await screen.findByText('Product created. The main image was uploaded.')).toBeInTheDocument()
    expect((api.sent('POST', IMAGES_PATH)[0].body as FormData).get('image')).toHaveProperty('name', 'photo.webp')
  })

  it('keeps the product and explains when the image upload fails', async () => {
    const api = await createWithImage({ status: 502, message: 'The image could not be stored.' })

    expect(await screen.findByText(/The image wasn't uploaded: The image could not be stored\./)).toBeInTheDocument()
    expect(api.sent('POST', '/products/')).toHaveLength(1)
  })
})

describe('product removal', () => {
  async function confirmDelete(user: ReturnType<typeof renderApp>['user']) {
    await user.click(await screen.findByRole('button', { name: 'Delete' }))
    await user.click(within(screen.getByRole('dialog')).getByRole('button', { name: 'Delete product' }))
  }

  it('returns to the list after a permanent delete', async () => {
    mockApi({
      ...base,
      [`GET ${PRODUCT_PATH}`]: { data: { product } },
      [`DELETE ${PRODUCT_PATH}`]: { message: 'Product deleted.', data: { result: 'DELETED' } },
      'GET /products/my/': { data: page([]) },
    })
    const { user } = renderApp(`/seller/products/${product.id}`)

    await confirmDelete(user)

    expect(await screen.findByText('Product deleted.')).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: 'Products' })).toBeInTheDocument()
  })

  it('shows the archived state and lets the seller restore it', async () => {
    let current = product
    mockApi({
      ...base,
      [`GET ${PRODUCT_PATH}`]: () => ({ data: { product: current } }),
      [`DELETE ${PRODUCT_PATH}`]: () => {
        current = archived
        return { message: 'Product archived.', data: { result: 'ARCHIVED' } }
      },
      [`POST ${PRODUCT_PATH}restore/`]: {
        message: 'Product restored.',
        data: { product: { ...product, is_active: false } },
      },
    })
    const { user } = renderApp(`/seller/products/${product.id}`)

    await confirmDelete(user)
    expect(await screen.findByText('Product archived.')).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Edit details' })).not.toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: 'Restore product' }))
    await user.click(within(screen.getByRole('dialog')).getByRole('button', { name: 'Restore product' }))
    expect(await screen.findByText('Product restored.')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Activate' })).toBeInTheDocument()
  })

  it('keeps the dialog open when the server refuses', async () => {
    mockApi({
      ...base,
      [`GET ${PRODUCT_PATH}`]: { data: { product } },
      [`DELETE ${PRODUCT_PATH}`]: { status: 403, message: 'Your shop cannot sell right now.' },
    })
    const { user } = renderApp(`/seller/products/${product.id}`)

    await confirmDelete(user)

    expect(await within(screen.getByRole('dialog')).findByText('Your shop cannot sell right now.')).toBeInTheDocument()
  })

  it('filters archived products', async () => {
    const api = mockApi({ ...base, 'GET /products/my/': { data: page([archived]) } })
    renderApp('/seller/products?is_active=archived')

    expect(await screen.findByRole('cell', { name: 'Archived' })).toBeInTheDocument()
    await waitFor(() => expect(api.sent('GET', '/products/my/')[0].query.get('archived')).toBe('true'))
  })
})

describe('product filters and sorting', () => {
  const LIST_PATH = '/products/my/'

  function lastQuery(api: ReturnType<typeof mockApi>) {
    return api.sent('GET', LIST_PATH).at(-1)?.query
  }

  it('applies filters from the icon menu and clears them without resetting the sort', async () => {
    const api = mockApi({ ...base, [`GET ${LIST_PATH}`]: { data: page([product]) } })
    const { user } = renderApp('/seller/products?ordering=name')
    await screen.findByText(product.name)

    await user.click(screen.getByRole('button', { name: 'Filter products' }))
    const panel = within(screen.getByRole('form', { name: 'Filter products' }))
    await user.type(panel.getByLabelText('Search'), 'saree')
    await user.selectOptions(panel.getByLabelText('Stock'), 'true')
    await user.click(panel.getByRole('button', { name: 'Apply filters' }))

    await waitFor(() => expect(lastQuery(api)?.get('search')).toBe('saree'))
    expect(lastQuery(api)?.get('in_stock')).toBe('true')
    expect(lastQuery(api)?.get('ordering')).toBe('name')

    await user.click(await screen.findByRole('button', { name: 'Filter products, 2 applied' }))
    await user.click(screen.getByRole('button', { name: 'Clear filters' }))
    await waitFor(() => expect(lastQuery(api)?.has('search')).toBe(false))
    expect(lastQuery(api)?.get('ordering')).toBe('name')
  })

  it('keeps the filter menu open when the price range is invalid', async () => {
    const api = mockApi({ ...base, [`GET ${LIST_PATH}`]: { data: page([product]) } })
    const { user } = renderApp('/seller/products')
    await screen.findByText(product.name)

    await user.click(screen.getByRole('button', { name: 'Filter products' }))
    await user.type(screen.getByLabelText(/Min price/), '500')
    await user.type(screen.getByLabelText(/Max price/), '100{Enter}')

    expect(await screen.findByText('Max price must be at least the min price.')).toBeVisible()
    expect(api.sent('GET', LIST_PATH)).toHaveLength(1)
  })

  it('sorts from the icon menu', async () => {
    const api = mockApi({ ...base, [`GET ${LIST_PATH}`]: { data: page([product]) } })
    const { user } = renderApp('/seller/products')
    await screen.findByText(product.name)

    await user.click(screen.getByRole('button', { name: 'Sort products: Newest first' }))
    await user.click(screen.getByRole('button', { name: 'Price: low to high' }))

    await waitFor(() => expect(lastQuery(api)?.get('ordering')).toBe('price'))
    expect(await screen.findByRole('button', { name: 'Sort products: Price: low to high' })).toBeInTheDocument()
  })
})

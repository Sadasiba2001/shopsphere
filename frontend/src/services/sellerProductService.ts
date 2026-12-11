import type {
  ManagedProduct,
  Paginated,
  ProductCreateInput,
  ProductImage,
  ProductInput,
  ProductOptionInput,
  ProductOrdering,
} from '../types'
import { apiRequest } from './api'

export interface SellerProductListParams {
  search?: string
  category?: number
  brand?: string
  isActive?: boolean
  archived?: boolean
  inStock?: boolean
  minPrice?: string
  maxPrice?: string
  ordering?: ProductOrdering
  page?: number
  pageSize?: number
}

export interface ProductResult {
  product: ManagedProduct
  message: string
}

export interface ImageUpload {
  image: File
  altText?: string
  isPrimary?: boolean
}

export async function listMyProducts(params: SellerProductListParams = {}): Promise<Paginated<ManagedProduct>> {
  const response = await apiRequest<Paginated<ManagedProduct>>('/products/my/', {
    query: {
      search: params.search,
      category: params.category,
      brand: params.brand,
      is_active: params.isActive,
      archived: params.archived,
      in_stock: params.inStock,
      min_price: params.minPrice,
      max_price: params.maxPrice,
      ordering: params.ordering,
      page: params.page,
      page_size: params.pageSize,
    },
  })
  return response.data
}

export async function countMyProducts(params: Pick<SellerProductListParams, 'isActive' | 'inStock'> = {}): Promise<number> {
  return (await listMyProducts({ ...params, pageSize: 1 })).count
}

export async function getMyProduct(productId: number): Promise<ManagedProduct> {
  const response = await apiRequest<{ product: ManagedProduct }>(`/products/my/${productId}/`)
  return response.data.product
}

export async function createProduct(input: ProductCreateInput): Promise<ProductResult> {
  const response = await apiRequest<{ product: ManagedProduct }>('/products/', { method: 'POST', body: input })
  return { product: response.data.product, message: response.message }
}

export async function updateMyProduct(productId: number, changes: ProductInput): Promise<ProductResult> {
  const response = await apiRequest<{ product: ManagedProduct }>(`/products/my/${productId}/`, {
    method: 'PATCH',
    body: changes,
  })
  return { product: response.data.product, message: response.message }
}

export async function setMyProductActive(productId: number, active: boolean): Promise<ProductResult> {
  const response = await apiRequest<{ product: ManagedProduct }>(
    `/products/my/${productId}/${active ? 'activate' : 'deactivate'}/`,
    { method: 'POST' },
  )
  return { product: response.data.product, message: response.message }
}

export async function uploadProductImage(productId: number, upload: ImageUpload): Promise<{ image: ProductImage; message: string }> {
  const form = new FormData()
  form.append('image', upload.image)
  if (upload.altText) {
    form.append('alt_text', upload.altText)
  }
  if (upload.isPrimary) {
    form.append('is_primary', 'true')
  }
  const response = await apiRequest<{ image: ProductImage }>(`/products/my/${productId}/images/`, {
    method: 'POST',
    body: form,
  })
  return { image: response.data.image, message: response.message }
}

export async function deleteProductImage(productId: number, imageId: number): Promise<string> {
  const response = await apiRequest<null>(`/products/my/${productId}/images/${imageId}/`, { method: 'DELETE' })
  return response.message
}

export async function setProductImageColor(productId: number, imageId: number, color: string): Promise<void> {
  await apiRequest(`/products/my/${productId}/images/${imageId}/`, { method: 'PATCH', body: { color } })
}

export async function setMainProductImage(productId: number, imageId: number): Promise<void> {
  await apiRequest(`/products/my/${productId}/images/${imageId}/`, { method: 'PATCH', body: { is_primary: true } })
}

export async function replaceProductImage(
  productId: number,
  imageId: number,
  image: File,
): Promise<{ image: ProductImage; message: string }> {
  const form = new FormData()
  form.append('image', image)
  const response = await apiRequest<{ image: ProductImage }>(`/products/my/${productId}/images/${imageId}/replace/`, {
    method: 'POST',
    body: form,
  })
  return { image: response.data.image, message: response.message }
}

export async function removeMyProduct(
  productId: number,
): Promise<{ result: 'DELETED' | 'ARCHIVED'; message: string }> {
  const response = await apiRequest<{ result: 'DELETED' | 'ARCHIVED' }>(`/products/my/${productId}/`, {
    method: 'DELETE',
  })
  return { result: response.data.result, message: response.message }
}

export async function restoreMyProduct(productId: number): Promise<ProductResult> {
  const response = await apiRequest<{ product: ManagedProduct }>(`/products/my/${productId}/restore/`, { method: 'POST' })
  return { product: response.data.product, message: response.message }
}

async function optionRequest(productId: number, path: string, method: 'POST' | 'DELETE', body?: unknown): Promise<ProductResult> {
  const response = await apiRequest<{ product: ManagedProduct }>(`/products/my/${productId}/variants/${path}`, {
    method,
    body,
  })
  return { product: response.data.product, message: response.message }
}

export function addProductOptions(productId: number, options: ProductOptionInput[]): Promise<ProductResult> {
  return optionRequest(productId, '', 'POST', { options })
}

export function setProductOptionActive(productId: number, optionId: number, active: boolean): Promise<ProductResult> {
  return optionRequest(productId, `${optionId}/${active ? 'activate' : 'deactivate'}/`, 'POST')
}

export function removeProductOption(productId: number, optionId: number): Promise<ProductResult> {
  return optionRequest(productId, `${optionId}/`, 'DELETE')
}

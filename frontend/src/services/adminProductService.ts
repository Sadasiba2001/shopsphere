import type { AdminProduct, Paginated, ProductOrdering } from '../types'
import { apiRequest } from './api'

export interface ProductListParams {
  search?: string
  category?: number
  shop?: number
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

export interface ProductActionResult {
  product: AdminProduct
  message: string
}

export async function listProducts(params: ProductListParams = {}): Promise<Paginated<AdminProduct>> {
  const response = await apiRequest<Paginated<AdminProduct>>('/products/admin/', {
    query: {
      search: params.search,
      category: params.category,
      shop: params.shop,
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

export async function countProducts(params: Pick<ProductListParams, 'isActive'> = {}): Promise<number> {
  const products = await listProducts({ ...params, pageSize: 1 })
  return products.count
}

export async function getProduct(productId: number): Promise<AdminProduct> {
  const response = await apiRequest<{ product: AdminProduct }>(`/products/admin/${productId}/`)
  return response.data.product
}

export function activateProduct(productId: number): Promise<ProductActionResult> {
  return setProductActive(productId, 'activate')
}

export function deactivateProduct(productId: number): Promise<ProductActionResult> {
  return setProductActive(productId, 'deactivate')
}

async function setProductActive(productId: number, action: 'activate' | 'deactivate'): Promise<ProductActionResult> {
  const response = await apiRequest<{ product: AdminProduct }>(`/products/admin/${productId}/${action}/`, {
    method: 'POST',
  })
  return { product: response.data.product, message: response.message }
}

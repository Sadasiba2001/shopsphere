import type { CatalogProduct, Paginated, ProductOrdering } from '../types'
import { apiRequest } from './api'

export interface CatalogParams {
  search?: string
  category?: number
  brand?: string
  minPrice?: string
  maxPrice?: string
  inStock?: boolean
  ordering?: ProductOrdering
  page?: number
  pageSize?: number
}

function catalogQuery(params: CatalogParams) {
  return {
    search: params.search,
    category: params.category,
    brand: params.brand,
    min_price: params.minPrice,
    max_price: params.maxPrice,
    in_stock: params.inStock,
    ordering: params.ordering,
    page: params.page,
    page_size: params.pageSize,
  }
}

export async function listCatalogProducts(params: CatalogParams = {}): Promise<Paginated<CatalogProduct>> {
  const response = await apiRequest<Paginated<CatalogProduct>>('/products/', {
    query: catalogQuery(params),
    auth: false,
  })
  return response.data
}

export async function listShopProducts(shopSlug: string, params: CatalogParams = {}): Promise<Paginated<CatalogProduct>> {
  const response = await apiRequest<Paginated<CatalogProduct>>(`/shops/${encodeURIComponent(shopSlug)}/products/`, {
    query: catalogQuery(params),
    auth: false,
  })
  return response.data
}

export async function listCategoryProducts(
  categorySlug: string,
  params: CatalogParams = {},
): Promise<Paginated<CatalogProduct>> {
  const response = await apiRequest<Paginated<CatalogProduct>>(
    `/categories/${encodeURIComponent(categorySlug)}/products/`,
    { query: catalogQuery(params), auth: false },
  )
  return response.data
}

export async function getCatalogProduct(slug: string): Promise<CatalogProduct> {
  const response = await apiRequest<{ product: CatalogProduct }>(`/products/${encodeURIComponent(slug)}/`, {
    auth: false,
  })
  return response.data.product
}

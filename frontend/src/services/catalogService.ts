import type { CatalogProduct, CatalogProductCard, HomeCatalog, Paginated, ProductOrdering } from '../types'
import { apiRequest } from './api'
import { cachedRequest } from './requestCache'

const HOME_CATALOG_CACHE_MS = 60_000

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

export async function listCatalogProducts(params: CatalogParams = {}): Promise<Paginated<CatalogProductCard>> {
  const response = await apiRequest<Paginated<CatalogProductCard>>('/products/', {
    query: catalogQuery(params),
    auth: false,
  })
  return response.data
}

export async function listShopProducts(
  shopSlug: string,
  params: CatalogParams = {},
): Promise<Paginated<CatalogProductCard>> {
  const response = await apiRequest<Paginated<CatalogProductCard>>(
    `/shops/${encodeURIComponent(shopSlug)}/products/`,
    { query: catalogQuery(params), auth: false },
  )
  return response.data
}

export async function listCategoryProducts(
  categorySlug: string,
  params: CatalogParams = {},
): Promise<Paginated<CatalogProductCard>> {
  const response = await apiRequest<Paginated<CatalogProductCard>>(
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

export function getHomeCatalog(): Promise<HomeCatalog> {
  return cachedRequest(
    'home-catalog',
    async () => (await apiRequest<HomeCatalog>('/catalog/home/', { auth: false })).data,
    HOME_CATALOG_CACHE_MS,
  )
}

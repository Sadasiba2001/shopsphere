import type { Paginated, WishlistItem } from '../types'
import { apiRequest } from './api'

export async function listWishlist(page: number, pageSize: number): Promise<Paginated<WishlistItem>> {
  const response = await apiRequest<Paginated<WishlistItem>>('/customer/wishlist/', {
    query: { page, page_size: pageSize },
  })
  return response.data
}

export async function getWishlistProductIds(): Promise<number[]> {
  const response = await apiRequest<{ product_ids: number[] }>('/customer/wishlist/product-ids/')
  return response.data.product_ids
}

export async function addToWishlist(productId: number): Promise<string> {
  const response = await apiRequest('/customer/wishlist/', { method: 'POST', body: { product_id: productId } })
  return response.message
}

export async function removeFromWishlist(productId: number): Promise<string> {
  const response = await apiRequest(`/customer/wishlist/${productId}/`, { method: 'DELETE' })
  return response.message
}

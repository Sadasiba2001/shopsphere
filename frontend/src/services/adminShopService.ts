import type { AdminShop, NameOrdering, Paginated, ShopStatus } from '../types'
import { apiRequest } from './api'

export interface ShopListParams {
  status?: ShopStatus
  search?: string
  ordering?: NameOrdering
  page?: number
  pageSize?: number
}

export interface ShopActionResult {
  shop: AdminShop
  message: string
}

export async function listShops({
  status,
  search,
  ordering,
  page,
  pageSize,
}: ShopListParams = {}): Promise<Paginated<AdminShop>> {
  const response = await apiRequest<Paginated<AdminShop>>('/shops/admin/', {
    query: { status, search, ordering, page, page_size: pageSize },
  })
  return response.data
}

export async function getShop(shopId: number): Promise<AdminShop> {
  const response = await apiRequest<{ shop: AdminShop }>(`/shops/admin/${shopId}/`)
  return response.data.shop
}

export function approveShop(shopId: number): Promise<ShopActionResult> {
  return runShopAction(shopId, 'approve')
}

export function rejectShop(shopId: number, reason: string): Promise<ShopActionResult> {
  return runShopAction(shopId, 'reject', { reason })
}

export function suspendShop(shopId: number, reason: string): Promise<ShopActionResult> {
  return runShopAction(shopId, 'suspend', { reason })
}

export function reactivateShop(shopId: number): Promise<ShopActionResult> {
  return runShopAction(shopId, 'reactivate')
}

async function runShopAction(shopId: number, action: string, body?: { reason: string }): Promise<ShopActionResult> {
  const response = await apiRequest<{ shop: AdminShop }>(`/shops/admin/${shopId}/${action}/`, {
    method: 'POST',
    body,
  })
  return { shop: response.data.shop, message: response.message }
}

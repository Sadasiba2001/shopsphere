import type { Shop, ShopDetailsInput } from '../types'
import { apiRequest } from './api'

export interface ShopResult {
  shop: Shop
  message: string
}

async function shopRequest(path: string, method: 'GET' | 'POST' | 'PATCH', body?: ShopDetailsInput): Promise<ShopResult> {
  const response = await apiRequest<{ shop: Shop }>(path, { method, body })
  return { shop: response.data.shop, message: response.message }
}

export async function getMyShop(): Promise<Shop> {
  return (await shopRequest('/shops/me/', 'GET')).shop
}

export function createShop(details: ShopDetailsInput): Promise<ShopResult> {
  return shopRequest('/shops/', 'POST', details)
}

export function updateMyShop(changes: ShopDetailsInput): Promise<ShopResult> {
  return shopRequest('/shops/me/', 'PATCH', changes)
}

export function submitMyShop(): Promise<ShopResult> {
  return shopRequest('/shops/me/submit/', 'POST')
}

export function resubmitMyShop(): Promise<ShopResult> {
  return shopRequest('/shops/me/resubmit/', 'POST')
}

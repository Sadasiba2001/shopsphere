import type { Cart } from '../types'
import { apiRequest } from './api'

export interface CartResult {
  cart: Cart
  message: string
}

async function cartRequest(path: string, method: 'GET' | 'POST' | 'PATCH' | 'DELETE', body?: unknown): Promise<CartResult> {
  const response = await apiRequest<{ cart: Cart }>(path, { method, body })
  return { cart: response.data.cart, message: response.message }
}

export async function getCart(): Promise<Cart> {
  return (await cartRequest('/customer/cart/', 'GET')).cart
}

export function addCartItem(productId: number, quantity: number, variantId?: number): Promise<CartResult> {
  return cartRequest('/customer/cart/items/', 'POST', { product_id: productId, variant_id: variantId, quantity })
}

export function updateCartItem(itemId: number, quantity: number): Promise<CartResult> {
  return cartRequest(`/customer/cart/items/${itemId}/`, 'PATCH', { quantity })
}

export function removeCartItem(itemId: number): Promise<CartResult> {
  return cartRequest(`/customer/cart/items/${itemId}/`, 'DELETE')
}

export function clearCart(): Promise<CartResult> {
  return cartRequest('/customer/cart/clear/', 'DELETE')
}

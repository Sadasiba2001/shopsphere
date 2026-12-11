import type { DateOrdering, OrderStatus, Paginated, SellerOrder } from '../types'
import { apiRequest } from './api'

export type SellerOrderAction = 'confirm' | 'process' | 'ship' | 'deliver'

export interface SellerOrderListParams {
  status?: OrderStatus
  ordering?: DateOrdering
  page?: number
  pageSize?: number
}

export interface SellerOrderResult {
  order: SellerOrder
  message: string
}

export async function listSellerOrders({ status, ordering, page, pageSize }: SellerOrderListParams = {}): Promise<
  Paginated<SellerOrder>
> {
  const response = await apiRequest<Paginated<SellerOrder>>('/orders/seller/', {
    query: { status, ordering, page, page_size: pageSize },
  })
  return response.data
}

export async function getSellerOrder(orderId: number): Promise<SellerOrder> {
  const response = await apiRequest<{ order: SellerOrder }>(`/orders/seller/${orderId}/`)
  return response.data.order
}

export async function runSellerOrderAction(orderId: number, action: SellerOrderAction): Promise<SellerOrderResult> {
  const response = await apiRequest<{ order: SellerOrder }>(`/orders/seller/${orderId}/${action}/`, { method: 'POST' })
  return { order: response.data.order, message: response.message }
}

export async function cancelSellerItems(
  orderId: number,
  itemIds: number[],
  reason: string,
): Promise<SellerOrderResult> {
  const response = await apiRequest<{ order: SellerOrder }>(`/orders/seller/${orderId}/cancel/`, {
    method: 'POST',
    body: { item_ids: itemIds, reason },
  })
  return { order: response.data.order, message: response.message }
}

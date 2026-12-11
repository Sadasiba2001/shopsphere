import type { Order, OrderStatus, OrderTracking, Paginated } from '../types'
import { apiRequest } from './api'

export interface OrderListParams {
  status?: OrderStatus
  page?: number
  pageSize?: number
}

export interface OrderResult {
  order: Order
  message: string
}

export interface PlaceOrderInput {
  addressId: number
  customerNotes: string
  expectedTotal: string
  couponCode: string
}

export async function placeOrder(input: PlaceOrderInput): Promise<OrderResult> {
  const response = await apiRequest<{ order: Order }>('/customer/orders/', {
    method: 'POST',
    body: {
      address_id: input.addressId,
      customer_notes: input.customerNotes,
      expected_total: input.expectedTotal,
      coupon_code: input.couponCode,
    },
  })
  return { order: response.data.order, message: response.message }
}

export async function listMyOrders({ status, page, pageSize }: OrderListParams = {}): Promise<Paginated<Order>> {
  const response = await apiRequest<Paginated<Order>>('/customer/orders/', {
    query: { status, page, page_size: pageSize },
  })
  return response.data
}

export async function getMyOrder(orderId: number): Promise<Order> {
  const response = await apiRequest<{ order: Order }>(`/customer/orders/${orderId}/`)
  return response.data.order
}

export async function getMyOrderTracking(orderId: number): Promise<OrderTracking> {
  const response = await apiRequest<{ tracking: OrderTracking }>(`/customer/orders/${orderId}/tracking/`)
  return response.data.tracking
}

export async function cancelMyOrder(orderId: number, reason: string): Promise<OrderResult> {
  const response = await apiRequest<{ order: Order }>(`/customer/orders/${orderId}/cancel/`, {
    method: 'POST',
    body: { reason },
  })
  return { order: response.data.order, message: response.message }
}

export async function cancelMyOrderItem(orderId: number, itemId: number, reason: string): Promise<OrderResult> {
  const response = await apiRequest<{ order: Order }>(`/customer/orders/${orderId}/items/${itemId}/cancel/`, {
    method: 'POST',
    body: { reason },
  })
  return { order: response.data.order, message: response.message }
}

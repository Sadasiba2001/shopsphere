import type { AdminOrder, AmountOrdering, OrderPaymentStatus, OrderStatus, Paginated } from '../types'
import { apiRequest } from './api'

export interface AdminOrderListParams {
  status?: OrderStatus
  paymentStatus?: OrderPaymentStatus
  search?: string
  customer?: number
  shop?: number
  ordering?: AmountOrdering
  page?: number
  pageSize?: number
}

export async function listAdminOrders({
  status,
  paymentStatus,
  search,
  customer,
  shop,
  ordering,
  page,
  pageSize,
}: AdminOrderListParams = {}): Promise<Paginated<AdminOrder>> {
  const response = await apiRequest<Paginated<AdminOrder>>('/orders/admin/', {
    query: { status, payment_status: paymentStatus, search, customer, shop, ordering, page, page_size: pageSize },
  })
  return response.data
}

export async function getAdminOrder(orderId: number): Promise<AdminOrder> {
  const response = await apiRequest<{ order: AdminOrder }>(`/orders/admin/${orderId}/`)
  return response.data.order
}

import type { AdminPayment, AdminRefund, AmountOrdering, Paginated, PaymentStatus } from '../types'
import { apiRequest } from './api'

export interface AdminPaymentListParams {
  status?: PaymentStatus
  search?: string
  orderNumber?: string
  dateFrom?: string
  dateTo?: string
  ordering?: AmountOrdering
  page?: number
  pageSize?: number
}

export interface RefundInput {
  payment_id: number
  amount?: string
  reason: string
}

interface RefundResult {
  refund: AdminRefund
  message: string
}

export async function listAdminPayments({
  status,
  search,
  orderNumber,
  dateFrom,
  dateTo,
  ordering,
  page,
  pageSize,
}: AdminPaymentListParams = {}): Promise<Paginated<AdminPayment>> {
  const response = await apiRequest<Paginated<AdminPayment>>('/payments/admin/', {
    query: {
      status,
      search,
      order_number: orderNumber,
      date_from: dateFrom,
      date_to: dateTo,
      ordering,
      page,
      page_size: pageSize,
    },
  })
  return response.data
}

export async function getAdminPayment(paymentId: number): Promise<AdminPayment> {
  const response = await apiRequest<{ payment: AdminPayment }>(`/payments/admin/${paymentId}/`)
  return response.data.payment
}

export async function syncAdminPayment(paymentId: number): Promise<AdminPayment> {
  const response = await apiRequest<{ payment: AdminPayment }>(`/payments/admin/${paymentId}/sync/`, { method: 'POST' })
  return response.data.payment
}

async function postRefund(path: string, body?: RefundInput): Promise<RefundResult> {
  const response = await apiRequest<{ refund: AdminRefund }>(path, { method: 'POST', body })
  return { refund: response.data.refund, message: response.message }
}

export function createRefund(input: RefundInput): Promise<RefundResult> {
  return postRefund('/payments/admin/refunds/', input)
}

export function retryRefund(refundId: number): Promise<RefundResult> {
  return postRefund(`/payments/admin/refunds/${refundId}/retry/`)
}

export function syncRefund(refundId: number): Promise<RefundResult> {
  return postRefund(`/payments/admin/refunds/${refundId}/sync/`)
}

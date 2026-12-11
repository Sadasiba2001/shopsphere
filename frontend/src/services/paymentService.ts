import type { Paginated, Payment, PaymentCheckout, PaymentConfirmation } from '../types'
import { apiRequest } from './api'

export async function initiatePayment(orderId: number): Promise<PaymentCheckout> {
  const response = await apiRequest<{ payment: PaymentCheckout }>('/customer/payments/initiate/', {
    method: 'POST',
    body: { order_id: orderId },
  })
  return response.data.payment
}

export async function verifyPayment(confirmation: PaymentConfirmation): Promise<Payment> {
  const response = await apiRequest<{ payment: Payment }>('/customer/payments/verify/', {
    method: 'POST',
    body: confirmation,
  })
  return response.data.payment
}

export async function reportPaymentFailure(razorpayOrderId: string, razorpayPaymentId: string): Promise<Payment> {
  const response = await apiRequest<{ payment: Payment }>('/customer/payments/failure/', {
    method: 'POST',
    body: { razorpay_order_id: razorpayOrderId, razorpay_payment_id: razorpayPaymentId },
  })
  return response.data.payment
}

export async function syncPayment(paymentId: number): Promise<Payment> {
  const response = await apiRequest<{ payment: Payment }>(`/customer/payments/${paymentId}/sync/`, { method: 'POST' })
  return response.data.payment
}

export async function listOrderPayments(orderId: number): Promise<Payment[]> {
  const response = await apiRequest<Paginated<Payment>>('/customer/payments/', { query: { order: orderId } })
  return response.data.results
}

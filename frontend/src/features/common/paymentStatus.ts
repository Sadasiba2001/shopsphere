import type { BadgeTone, OrderPaymentStatus, PaymentStatus, RefundStatus } from '../../types'

export const PAYMENT_STATUSES: PaymentStatus[] = [
  'PENDING',
  'PROCESSING',
  'SUCCESS',
  'FAILED',
  'REFUND_PENDING',
  'PARTIALLY_REFUNDED',
  'REFUNDED',
]

export const PAYMENT_STATUS_LABELS: Record<PaymentStatus, string> = {
  PENDING: 'Not completed',
  PROCESSING: 'Processing',
  SUCCESS: 'Paid',
  FAILED: 'Failed',
  REFUND_PENDING: 'Refund in progress',
  PARTIALLY_REFUNDED: 'Partly refunded',
  REFUNDED: 'Refunded',
}

export const PAYMENT_STATUS_TONES: Record<PaymentStatus, BadgeTone> = {
  PENDING: 'warning',
  PROCESSING: 'info',
  SUCCESS: 'success',
  FAILED: 'error',
  REFUND_PENDING: 'info',
  PARTIALLY_REFUNDED: 'neutral',
  REFUNDED: 'neutral',
}

export const ORDER_PAYMENT_STATUSES: OrderPaymentStatus[] = ['UNPAID', 'PAID', 'PARTIALLY_REFUNDED', 'REFUNDED']

export const ORDER_PAYMENT_STATUS_LABELS: Record<OrderPaymentStatus, string> = {
  UNPAID: 'Unpaid',
  PAID: 'Paid',
  PARTIALLY_REFUNDED: 'Partly refunded',
  REFUNDED: 'Refunded',
}

export const ORDER_PAYMENT_STATUS_TONES: Record<OrderPaymentStatus, BadgeTone> = {
  UNPAID: 'warning',
  PAID: 'success',
  PARTIALLY_REFUNDED: 'neutral',
  REFUNDED: 'neutral',
}

export const REFUND_STATUS_LABELS: Record<RefundStatus, string> = {
  PENDING: 'In progress',
  PROCESSED: 'Refunded',
  FAILED: 'Failed',
}

export const REFUND_STATUS_TONES: Record<RefundStatus, BadgeTone> = {
  PENDING: 'info',
  PROCESSED: 'success',
  FAILED: 'error',
}

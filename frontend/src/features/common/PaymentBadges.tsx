import { Badge } from '../../components/ui/Badge'
import type { OrderPaymentStatus, PaymentStatus, RefundStatus } from '../../types'
import {
  ORDER_PAYMENT_STATUS_LABELS,
  ORDER_PAYMENT_STATUS_TONES,
  PAYMENT_STATUS_LABELS,
  PAYMENT_STATUS_TONES,
  REFUND_STATUS_LABELS,
  REFUND_STATUS_TONES,
} from './paymentStatus'

export function PaymentStatusBadge({ status }: { status: PaymentStatus }) {
  return <Badge tone={PAYMENT_STATUS_TONES[status]}>{PAYMENT_STATUS_LABELS[status]}</Badge>
}

export function OrderPaymentBadge({ status }: { status: OrderPaymentStatus }) {
  return <Badge tone={ORDER_PAYMENT_STATUS_TONES[status]}>{ORDER_PAYMENT_STATUS_LABELS[status]}</Badge>
}

export function RefundStatusBadge({ status }: { status: RefundStatus }) {
  return <Badge tone={REFUND_STATUS_TONES[status]}>{REFUND_STATUS_LABELS[status]}</Badge>
}

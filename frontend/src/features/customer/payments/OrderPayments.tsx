import { useCallback } from 'react'
import { Link } from 'react-router-dom'

import { PageLoader } from '../../../components/common/PageLoader'
import { LoadError } from '../../../components/common/LoadError'
import { useAsync } from '../../../hooks/useAsync'
import { listOrderPayments } from '../../../services/paymentService'
import type { Order, Payment, Refund } from '../../../types'
import { formatCurrency } from '../../../utils/formatCurrency'
import { formatDateTime } from '../../../utils/formatDate'
import { OrderPaymentBadge, PaymentStatusBadge, RefundStatusBadge } from '../../common/PaymentBadges'

function RefundLine({ refund }: { refund: Refund }) {
  return (
    <li className="order-timeline-entry">
      <span className="cell-primary">
        Refund of {formatCurrency(refund.amount)} <RefundStatusBadge status={refund.status} />
      </span>
      <span className="cell-secondary">
        {formatDateTime(refund.created_at)} · {refund.reference}
      </span>
      <span className="text-pre-wrap">{refund.reason}</span>
    </li>
  )
}

function PaymentLine({ payment }: { payment: Payment }) {
  return (
    <>
      <li className="order-timeline-entry">
        <span className="cell-primary">
          Payment of {formatCurrency(payment.amount)} <PaymentStatusBadge status={payment.status} />
        </span>
        <span className="cell-secondary">
          {formatDateTime(payment.paid_at ?? payment.created_at)} · {payment.reference}
          {payment.method && ` · ${payment.method.toUpperCase()}`}
        </span>
        {payment.status === 'FAILED' && payment.failure_reason && <span>{payment.failure_reason}</span>}
      </li>
      {payment.refunds.map((refund) => (
        <RefundLine key={refund.id} refund={refund} />
      ))}
    </>
  )
}

export function OrderPayments({ order }: { order: Order }) {
  const loadPayments = useCallback(() => listOrderPayments(order.id), [order.id])
  const { data: payments, error, loading, reload } = useAsync(loadPayments)

  return (
    <section className="card" aria-label="Payment">
      <div className="card-header">
        <h2 className="card-title">Payment</h2>
        <OrderPaymentBadge status={order.payment_status} />
      </div>
      <div className="stack stack-sm">
        {loading && <PageLoader label="Loading payments" />}
        {error && (
          <LoadError title="We couldn't load the payments." onRetry={reload}>
            {error}
          </LoadError>
        )}
        {payments && payments.length > 0 && (
          <ol className="order-timeline">
            {payments.map((payment) => (
              <PaymentLine key={payment.id} payment={payment} />
            ))}
          </ol>
        )}
        {payments && payments.length === 0 && <p className="cell-secondary">No payments have been made yet.</p>}
        {order.is_payable && (
          <Link to={`/my-orders/${order.id}/payment`} className="btn btn-primary btn-block">
            Pay {formatCurrency(order.total_amount)}
          </Link>
        )}
      </div>
    </section>
  )
}

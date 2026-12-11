import { useCallback } from 'react'
import { Link, useLocation, useParams } from 'react-router-dom'

import { APP_NAME } from '../../../config/brand'
import { LoadError } from '../../../components/common/LoadError'
import { NotFound } from '../../../components/common/NotFound'
import { PageHeader } from '../../../components/common/PageHeader'
import { PageLoader } from '../../../components/common/PageLoader'
import { Alert } from '../../../components/ui/Alert'
import { Button } from '../../../components/ui/Button'
import { useAsync } from '../../../hooks/useAsync'
import { getMyOrder } from '../../../services/orderService'
import { listOrderPayments } from '../../../services/paymentService'
import type { Order, Payment } from '../../../types'
import { formatCurrency } from '../../../utils/formatCurrency'
import { parseId } from '../../../utils/queryParams'
import { OrderTotals } from '../../common/OrderTotals'
import { usePaymentFlow, type PaymentStage } from './usePaymentFlow'

const BUSY_LABELS: Partial<Record<PaymentStage['name'], string>> = {
  starting: 'Starting your payment',
  open: 'Complete your payment in the Razorpay window',
  confirming: 'Confirming your payment. Please keep this page open',
}

function loadOrderWithPayments(orderId: number) {
  return Promise.all([getMyOrder(orderId), listOrderPayments(orderId)]).then(([order, payments]) => ({
    order,
    payments,
  }))
}

function StageMessage({ stage }: { stage: PaymentStage }) {
  switch (stage.name) {
    case 'cancelled':
      return (
        <Alert tone="info" title="Payment not completed.">
          You closed the payment window. Your order is saved and you can pay for it now or later.
        </Alert>
      )
    case 'failed':
      return (
        <Alert tone="error" title="Your payment didn't go through.">
          {stage.message} Your order is saved and you can try again.
        </Alert>
      )
    case 'unconfirmed':
      return (
        <Alert tone="warning" title="We're still confirming your payment.">
          {stage.message} Don't pay again until the status is clear.
        </Alert>
      )
    default:
      return null
  }
}

function PaymentPanel({ order, latestPayment }: { order: Order; latestPayment?: Payment }) {
  const { stage, pay, checkStatus, canCheckStatus } = usePaymentFlow(order, latestPayment)
  const busyLabel = BUSY_LABELS[stage.name]

  if (stage.name === 'paid') {
    return (
      <section className="card stack stack-sm" aria-label="Payment">
        <Alert tone="success" title="Payment received.">
          Thank you. We received {formatCurrency(order.total_amount)} for order {order.order_number}.
        </Alert>
        <Link to={`/my-orders/${order.id}`} className="btn btn-primary">
          View order
        </Link>
      </section>
    )
  }

  if (!order.is_payable) {
    return (
      <section className="card stack stack-sm" aria-label="Payment">
        <Alert tone="info" title="This order can't be paid online.">
          Only pending or confirmed orders that haven't been paid yet can be paid.
        </Alert>
        <Link to={`/my-orders/${order.id}`} className="btn btn-secondary">
          View order
        </Link>
      </section>
    )
  }

  return (
    <section className="card stack stack-sm" aria-label="Payment">
      <h2 className="card-title">Pay with Razorpay</h2>
      <p className="cell-secondary">
        Pay by card, UPI, netbanking or wallet. Your card details go straight to Razorpay and are never stored by{' '}
        {APP_NAME}.
      </p>
      <StageMessage stage={stage} />
      {busyLabel ? (
        <PageLoader label={busyLabel} />
      ) : (
        <>
          {stage.name !== 'unconfirmed' && (
            <Button className="btn-block" onClick={pay}>
              {stage.name === 'failed' ? 'Try again' : 'Pay'} {formatCurrency(order.total_amount)}
            </Button>
          )}
          {canCheckStatus && (
            <Button
              variant={stage.name === 'unconfirmed' ? 'primary' : 'secondary'}
              className="btn-block"
              onClick={checkStatus}
            >
              Check payment status
            </Button>
          )}
          <Link to={`/my-orders/${order.id}`} className="btn btn-secondary btn-block">
            Pay later
          </Link>
        </>
      )}
    </section>
  )
}

function OrderPayment({ orderId }: { orderId: number }) {
  const location = useLocation()
  const placedMessage = (location.state as { placedMessage?: string } | null)?.placedMessage
  const load = useCallback(() => loadOrderWithPayments(orderId), [orderId])
  const { data, error, errorStatus, loading, reload } = useAsync(load)

  if (loading) {
    return <PageLoader label="Loading your order" />
  }
  if (errorStatus === 404) {
    return <NotFound title="Order not found" message={error ?? undefined} backTo="/my-orders" backLabel="Back to my orders" />
  }
  if (error || !data) {
    return (
      <LoadError title="We couldn't load this order." onRetry={reload}>
        {error}
      </LoadError>
    )
  }

  const { order, payments } = data
  return (
    <div className="store-page">
      <PageHeader
        breadcrumbs={
          <>
            <Link to="/my-orders">My orders</Link>
            <span aria-hidden="true">/</span>
            <Link to={`/my-orders/${order.id}`}>{order.order_number}</Link>
            <span aria-hidden="true">/</span>
            <span aria-current="page">Payment</span>
          </>
        }
        title="Payment"
      />
      {placedMessage && <Alert tone="success">{placedMessage}</Alert>}
      <div className="checkout-layout">
        <PaymentPanel order={order} latestPayment={payments[0]} />
        <OrderTotals order={order} />
      </div>
    </div>
  )
}

export function PaymentPage() {
  const { orderId } = useParams()
  const id = parseId(orderId)
  if (!id) {
    return <NotFound title="Order not found" backTo="/my-orders" backLabel="Back to my orders" />
  }
  return <OrderPayment key={id} orderId={id} />
}

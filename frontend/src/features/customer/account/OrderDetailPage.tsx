import { useCallback, useState } from 'react'
import { Link, useLocation, useParams } from 'react-router-dom'

import { ConfirmDialog } from '../../../components/common/ConfirmDialog'
import { NotFound } from '../../../components/common/NotFound'
import { PageHeader } from '../../../components/common/PageHeader'
import { PageLoader } from '../../../components/common/PageLoader'
import { Alert } from '../../../components/ui/Alert'
import { Button } from '../../../components/ui/Button'
import { useAsync } from '../../../hooks/useAsync'
import { ApiError, errorMessage } from '../../../services/api'
import { cancelMyOrder, cancelMyOrderItem, getMyOrder, getMyOrderTracking } from '../../../services/orderService'
import type { Order, OrderItem } from '../../../types'
import { formatCurrency } from '../../../utils/formatCurrency'
import { formatDateTime } from '../../../utils/formatDate'
import { parseId } from '../../../utils/queryParams'
import { orderItemName } from '../../../utils/productOptions'
import { DeliveryAddressSummary } from '../../common/DeliveryAddressSummary'
import { OrderHistoryList } from '../../common/OrderHistoryList'
import { OrderShopGroups } from '../../common/OrderShopGroups'
import { OrderStatusBadge } from '../../common/OrderStatusBadge'
import { OrderTotals } from '../../common/OrderTotals'
import { CANCEL_REASON_MAX_LENGTH } from '../../common/orderStatus'
import { OrderReturns } from '../../returns/OrderReturns'
import { OrderPayments } from '../payments/OrderPayments'
import { ReviewProductAction } from '../reviews/ReviewProductAction'

interface Feedback {
  tone: 'success' | 'error'
  message: string
}

type Cancellation = { scope: 'order' } | { scope: 'item'; item: OrderItem }

interface CancelDialogProps {
  order: Order
  cancellation: Cancellation
  submitting: boolean
  error: string | null
  onConfirm: (reason: string) => void
  onClose: () => void
}

function CancelDialog({ order, cancellation, submitting, error, onConfirm, onClose }: CancelDialogProps) {
  const forItem = cancellation.scope === 'item'
  const title = forItem ? 'Cancel item' : 'Cancel order'
  const refundable = order.payment_status === 'PAID' || order.payment_status === 'PARTIALLY_REFUNDED'
  return (
    <ConfirmDialog
      title={title}
      message={
        <>
          <p>
            {forItem
              ? `Cancel ${cancellation.item.quantity} × ${orderItemName(cancellation.item)} (${formatCurrency(cancellation.item.item_total)})? The rest of your order isn't affected.`
              : "Items that haven't shipped yet will be cancelled. Items already shipped or delivered can't be cancelled."}
          </p>
          {refundable && <p>We'll refund what you paid for the cancelled items to your original payment method.</p>}
        </>
      }
      confirmLabel={title}
      confirmVariant="danger"
      dismissLabel={forItem ? 'Keep item' : 'Keep order'}
      reasonField={{ label: 'Reason (optional)', maxLength: CANCEL_REASON_MAX_LENGTH, optional: true }}
      submitting={submitting}
      error={error}
      onConfirm={onConfirm}
      onCancel={() => !submitting && onClose()}
    />
  )
}

function loadOrderWithTracking(orderId: number) {
  return Promise.all([getMyOrder(orderId), getMyOrderTracking(orderId)]).then(([order, tracking]) => ({
    order,
    tracking,
  }))
}

function OrderDetail({ orderId }: { orderId: number }) {
  const location = useLocation()
  const placedMessage = (location.state as { placedMessage?: string } | null)?.placedMessage
  const loadOrder = useCallback(() => loadOrderWithTracking(orderId), [orderId])
  const { data, error, errorStatus, loading, reload } = useAsync(loadOrder)
  const [cancellation, setCancellation] = useState<Cancellation | null>(null)
  const [submitting, setSubmitting] = useState(false)
  const [cancelError, setCancelError] = useState<string | null>(null)
  const [feedback, setFeedback] = useState<Feedback | null>(
    placedMessage ? { tone: 'success', message: placedMessage } : null,
  )

  if (loading) {
    return <PageLoader label="Loading your order" />
  }

  if (errorStatus === 404) {
    return <NotFound title="Order not found" message={error ?? undefined} backTo="/my-orders" backLabel="Back to my orders" />
  }

  if (error || !data) {
    return (
      <Alert
        tone="error"
        title="We couldn't load this order."
        action={
          <Button variant="secondary" onClick={reload}>
            Try again
          </Button>
        }
      >
        {error}
      </Alert>
    )
  }

  const { order, tracking } = data
  const items = order.shops.flatMap((shop) => shop.items)
  const deliveredItems = items.filter((item) => item.status === 'DELIVERED')
  const cancellableCount = items.filter((item) => item.can_cancel).length

  const openCancellation = (next: Cancellation) => {
    setCancelError(null)
    setCancellation(next)
  }

  const confirmCancel = async (reason: string) => {
    if (!cancellation) {
      return
    }
    setSubmitting(true)
    setCancelError(null)
    try {
      const result =
        cancellation.scope === 'item'
          ? await cancelMyOrderItem(order.id, cancellation.item.id, reason)
          : await cancelMyOrder(order.id, reason)
      setCancellation(null)
      setFeedback({ tone: 'success', message: result.message })
      reload()
    } catch (cancelFailure) {
      if (cancelFailure instanceof ApiError && cancelFailure.status === 409) {
        setCancellation(null)
        setFeedback({ tone: 'error', message: `${cancelFailure.message} The order has been refreshed.` })
        reload()
      } else {
        setCancelError(errorMessage(cancelFailure))
      }
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="stack">
      <PageHeader
        breadcrumbs={
          <>
            <Link to="/my-orders">My orders</Link>
            <span aria-hidden="true">/</span>
            <span aria-current="page">{order.order_number}</span>
          </>
        }
        title={order.order_number}
        badge={<OrderStatusBadge status={order.status} />}
        description={`Placed on ${formatDateTime(order.created_at)}`}
        actions={
          cancellableCount > 0 ? (
            <Button variant="danger" onClick={() => openCancellation({ scope: 'order' })}>
              Cancel order
            </Button>
          ) : undefined
        }
      />

      {feedback && (
        <Alert tone={feedback.tone} onDismiss={() => setFeedback(null)}>
          {feedback.message}
        </Alert>
      )}

      <div className="checkout-layout">
        <div className="stack">
          <OrderShopGroups
            shops={order.shops}
            history={tracking.history}
            renderAction={(item) =>
              item.status === 'DELIVERED' ? (
                <ReviewProductAction item={item} onSaved={(message) => setFeedback({ tone: 'success', message })} />
              ) : item.can_cancel && cancellableCount > 1 ? (
                <button
                  type="button"
                  className="link-button link-button-danger"
                  aria-label={`Cancel ${orderItemName(item)}`}
                  onClick={() => openCancellation({ scope: 'item', item })}
                >
                  Cancel item
                </button>
              ) : null
            }
          />
          {deliveredItems.length > 0 && <OrderReturns orderId={order.id} items={deliveredItems} />}
          <section className="card">
            <div className="card-header">
              <h2 className="card-title">Tracking</h2>
            </div>
            <OrderHistoryList history={tracking.history} />
          </section>
        </div>

        <div className="stack">
          <OrderPayments order={order} />
          <OrderTotals order={order}>
            <div className="summary-address">
              <p className="form-label">Delivering to</p>
              <DeliveryAddressSummary address={order.delivery_address} />
            </div>
            {order.customer_notes && (
              <div>
                <p className="form-label">Delivery notes</p>
                <p className="text-pre-wrap">{order.customer_notes}</p>
              </div>
            )}
          </OrderTotals>
        </div>
      </div>

      {cancellation && (
        <CancelDialog
          order={order}
          cancellation={cancellation}
          submitting={submitting}
          error={cancelError}
          onConfirm={confirmCancel}
          onClose={() => setCancellation(null)}
        />
      )}
    </div>
  )
}

export function OrderDetailPage() {
  const { orderId } = useParams()
  const id = parseId(orderId)
  if (!id) {
    return <NotFound title="Order not found" backTo="/my-orders" backLabel="Back to my orders" />
  }
  return <OrderDetail key={id} orderId={id} />
}

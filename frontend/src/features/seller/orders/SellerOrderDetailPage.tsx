import { useCallback, useState } from 'react'
import { Link, useParams } from 'react-router-dom'

import { ConfirmDialog } from '../../../components/common/ConfirmDialog'
import { NotFound } from '../../../components/common/NotFound'
import { PageHeader } from '../../../components/common/PageHeader'
import { PageLoader } from '../../../components/common/PageLoader'
import { Alert } from '../../../components/ui/Alert'
import { Button } from '../../../components/ui/Button'
import { useAsync } from '../../../hooks/useAsync'
import { ApiError, errorMessage } from '../../../services/api'
import { cancelSellerItems, getSellerOrder, runSellerOrderAction, type SellerOrderResult } from '../../../services/sellerOrderService'
import { formatCurrency } from '../../../utils/formatCurrency'
import { formatDateTime } from '../../../utils/formatDate'
import { parseId } from '../../../utils/queryParams'
import { DeliveryAddressSummary } from '../../common/DeliveryAddressSummary'
import { OrderHistoryList } from '../../common/OrderHistoryList'
import { OrderItemLines } from '../../common/OrderItemLines'
import { OrderPaymentBadge } from '../../common/PaymentBadges'
import { OrderStatusBadge } from '../../common/OrderStatusBadge'
import { CancelItemsDialog } from './CancelItemsDialog'
import { availableActions } from './sellerOrderActions'

interface Feedback {
  tone: 'success' | 'error'
  message: string
}

type PendingAction = ReturnType<typeof availableActions>[number]

function SellerOrderDetail({ orderId }: { orderId: number }) {
  const loadOrder = useCallback(() => getSellerOrder(orderId), [orderId])
  const { data: order, error, errorStatus, loading, reload, setData } = useAsync(loadOrder)
  const [pending, setPending] = useState<PendingAction | null>(null)
  const [cancelling, setCancelling] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [actionError, setActionError] = useState<string | null>(null)
  const [feedback, setFeedback] = useState<Feedback | null>(null)

  if (loading) {
    return <PageLoader label="Loading order" />
  }

  if (errorStatus === 404) {
    return <NotFound title="Order not found" message={error ?? undefined} backTo="/seller/orders" backLabel="Back to orders" />
  }

  if (error || !order) {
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

  const actions = availableActions(order.items)
  const cancellableItems = order.items.filter((item) => item.can_cancel)

  const closeDialogs = () => {
    setPending(null)
    setCancelling(false)
  }

  const submit = async (request: () => Promise<SellerOrderResult>) => {
    setSubmitting(true)
    setActionError(null)
    try {
      const result = await request()
      setData(result.order)
      setFeedback({ tone: 'success', message: result.message })
      closeDialogs()
    } catch (actionFailure) {
      if (actionFailure instanceof ApiError && actionFailure.status === 409) {
        closeDialogs()
        setFeedback({ tone: 'error', message: `${actionFailure.message} The order has been refreshed.` })
        reload()
      } else {
        setActionError(errorMessage(actionFailure))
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
            <Link to="/seller/orders">Orders</Link>
            <span aria-hidden="true">/</span>
            <span aria-current="page">{order.order_number}</span>
          </>
        }
        title={order.order_number}
        badge={
          <>
            <OrderStatusBadge status={order.status} />
            <OrderPaymentBadge status={order.payment_status} />
          </>
        }
        description={`Placed on ${formatDateTime(order.created_at)}`}
        actions={
          actions.length > 0 || cancellableItems.length > 0 ? (
            <div className="page-actions">
              {actions.map((config) => (
                <Button
                  key={config.action}
                  onClick={() => {
                    setActionError(null)
                    setPending(config)
                  }}
                >
                  {config.buttonLabel}
                </Button>
              ))}
              {cancellableItems.length > 0 && (
                <Button
                  variant="danger"
                  onClick={() => {
                    setActionError(null)
                    setCancelling(true)
                  }}
                >
                  Cancel items
                </Button>
              )}
            </div>
          ) : undefined
        }
      />

      {feedback && (
        <Alert tone={feedback.tone} onDismiss={() => setFeedback(null)}>
          {feedback.message}
        </Alert>
      )}

      <div className="grid content-grid">
        <section className="card" aria-label="Your items in this order">
          <div className="card-header">
            <h2 className="card-title">Your items</h2>
            <span className="cell-primary">{formatCurrency(order.items_total)}</span>
          </div>
          <OrderItemLines items={order.items} history={order.item_history} />
        </section>

        <section className="card">
          <div className="card-header">
            <h2 className="card-title">Ship to</h2>
          </div>
          <DeliveryAddressSummary address={order.delivery_address} />
          {order.customer_notes && (
            <div>
              <p className="form-label">Delivery notes</p>
              <p className="text-pre-wrap">{order.customer_notes}</p>
            </div>
          )}
        </section>
      </div>

      <section className="card">
        <div className="card-header">
          <h2 className="card-title">Item history</h2>
        </div>
        <OrderHistoryList history={order.item_history} />
      </section>

      {cancelling && (
        <CancelItemsDialog
          items={cancellableItems}
          submitting={submitting}
          error={actionError}
          onConfirm={(itemIds, reason) => submit(() => cancelSellerItems(order.id, itemIds, reason))}
          onClose={() => setCancelling(false)}
        />
      )}

      {pending && (
        <ConfirmDialog
          title={pending.buttonLabel}
          message={pending.describe(pending.count)}
          confirmLabel={pending.buttonLabel}
          submitting={submitting}
          error={actionError}
          onConfirm={() => submit(() => runSellerOrderAction(order.id, pending.action))}
          onCancel={() => !submitting && setPending(null)}
        />
      )}
    </div>
  )
}

export function SellerOrderDetailPage() {
  const { orderId } = useParams()
  const id = parseId(orderId)
  if (!id) {
    return <NotFound title="Order not found" backTo="/seller/orders" backLabel="Back to orders" />
  }
  return <SellerOrderDetail key={id} orderId={id} />
}

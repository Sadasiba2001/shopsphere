import { useCallback } from 'react'
import { Link, useParams } from 'react-router-dom'

import { DetailRow } from '../../../components/common/DetailRow'
import { EmailLink } from '../../../components/common/EmailLink'
import { NotFound } from '../../../components/common/NotFound'
import { PageHeader } from '../../../components/common/PageHeader'
import { PageLoader } from '../../../components/common/PageLoader'
import { Alert } from '../../../components/ui/Alert'
import { Button } from '../../../components/ui/Button'
import { useAsync } from '../../../hooks/useAsync'
import { getAdminOrder } from '../../../services/adminOrderService'
import { formatDateTime } from '../../../utils/formatDate'
import { formatName } from '../../../utils/formatName'
import { parseId } from '../../../utils/queryParams'
import { DeliveryAddressSummary } from '../../common/DeliveryAddressSummary'
import { OrderHistoryList } from '../../common/OrderHistoryList'
import { OrderShopGroups } from '../../common/OrderShopGroups'
import { OrderStatusBadge } from '../../common/OrderStatusBadge'
import { OrderPaymentBadge } from '../../common/PaymentBadges'
import { OrderTotals } from '../../common/OrderTotals'

function AdminOrderDetail({ orderId }: { orderId: number }) {
  const loadOrder = useCallback(() => getAdminOrder(orderId), [orderId])
  const { data: order, error, errorStatus, loading, reload } = useAsync(loadOrder)

  if (loading) {
    return <PageLoader label="Loading order" />
  }

  if (errorStatus === 404) {
    return <NotFound title="Order not found" message={error ?? undefined} backTo="/admin/orders" backLabel="Back to orders" />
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

  return (
    <div className="stack">
      <PageHeader
        breadcrumbs={
          <>
            <Link to="/admin/orders">Orders</Link>
            <span aria-hidden="true">/</span>
            <span aria-current="page">{order.order_number}</span>
          </>
        }
        title={order.order_number}
        badge={<OrderStatusBadge status={order.status} />}
        description={`Placed on ${formatDateTime(order.created_at)} · Last updated ${formatDateTime(order.updated_at)}`}
      />

      <div className="checkout-layout">
        <div className="stack">
          <OrderShopGroups shops={order.shops} history={order.history} />
          <section className="card">
            <div className="card-header">
              <h2 className="card-title">Status history</h2>
            </div>
            <OrderHistoryList history={order.history} />
          </section>
        </div>

        <div className="stack">
          <section className="card">
            <div className="card-header">
              <h2 className="card-title">Customer</h2>
              <Link to={`/admin/orders?customer=${order.customer.id}`}>Their orders</Link>
            </div>
            <dl className="detail-list">
              <DetailRow label="Name">{formatName(order.customer)}</DetailRow>
              <DetailRow label="Email">
                <EmailLink email={order.customer.email} />
              </DetailRow>
              <DetailRow label="User ID">{order.customer.id}</DetailRow>
            </dl>
          </section>

          <section className="card" aria-label="Payment">
            <div className="card-header">
              <h2 className="card-title">Payment</h2>
              <OrderPaymentBadge status={order.payment_status} />
            </div>
            <Link to={`/admin/payments?order_number=${order.order_number}`}>View payments and refunds</Link>
          </section>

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
    </div>
  )
}

export function AdminOrderDetailPage() {
  const { orderId } = useParams()
  const id = parseId(orderId)
  if (!id) {
    return <NotFound title="Order not found" backTo="/admin/orders" backLabel="Back to orders" />
  }
  return <AdminOrderDetail key={id} orderId={id} />
}

import { useCallback } from 'react'
import { Link } from 'react-router-dom'

import { PageHeader } from '../../../components/common/PageHeader'
import { PageLoader } from '../../../components/common/PageLoader'
import { Alert } from '../../../components/ui/Alert'
import { Button } from '../../../components/ui/Button'
import { Pagination } from '../../../components/ui/Pagination'
import { Table, type TableColumn } from '../../../components/ui/Table'
import { useAsync } from '../../../hooks/useAsync'
import { useFilterParams } from '../../../hooks/useFilterParams'
import { listMyOrders } from '../../../services/orderService'
import type { Order } from '../../../types'
import { formatCurrency } from '../../../utils/formatCurrency'
import { formatDate } from '../../../utils/formatDate'
import { parseOption, parsePage } from '../../../utils/queryParams'
import { OrderPaymentBadge } from '../../common/PaymentBadges'
import { OrderStatusBadge } from '../../common/OrderStatusBadge'
import { ORDER_STATUS_LABELS, ORDER_STATUSES } from '../../common/orderStatus'

const PAGE_SIZE = 10

const columns: TableColumn<Order>[] = [
  {
    key: 'order',
    header: 'Order',
    render: (order) => (
      <>
        <Link to={`/my-orders/${order.id}`} className="cell-primary">
          {order.order_number}
        </Link>
        <div className="cell-secondary">{order.shops.map((shop) => shop.name).join(', ')}</div>
      </>
    ),
  },
  { key: 'date', header: 'Placed', hideOn: 'mobile', render: (order) => formatDate(order.created_at) },
  { key: 'items', header: 'Items', hideOn: 'tablet', render: (order) => order.item_count },
  { key: 'total', header: 'Total', render: (order) => formatCurrency(order.total_amount) },
  { key: 'status', header: 'Status', render: (order) => <OrderStatusBadge status={order.status} /> },
  {
    key: 'payment',
    header: 'Payment',
    hideOn: 'mobile',
    render: (order) => <OrderPaymentBadge status={order.payment_status} />,
  },
  {
    key: 'actions',
    header: 'Actions',
    align: 'right',
    render: (order) => (
      <Link to={`/my-orders/${order.id}`} className="btn btn-secondary">
        View
      </Link>
    ),
  },
]

export function OrdersPage() {
  const { searchParams, updateParams } = useFilterParams()
  const page = parsePage(searchParams.get('page'))
  const status = parseOption(searchParams.get('status'), ORDER_STATUSES)

  const loadOrders = useCallback(() => listMyOrders({ status, page, pageSize: PAGE_SIZE }), [status, page])
  const { data, error, errorStatus, loading, reload } = useAsync(loadOrders)

  return (
    <div className="stack">
      <PageHeader title="My orders" />

      <div className="tabs page-tabs" role="tablist" aria-label="Filter orders by status">
        {[undefined, ...ORDER_STATUSES].map((tabStatus) => (
          <button
            key={tabStatus ?? 'ALL'}
            type="button"
            role="tab"
            className="tab"
            aria-selected={status === tabStatus}
            onClick={() => updateParams({ status: tabStatus ?? null })}
          >
            {tabStatus ? ORDER_STATUS_LABELS[tabStatus] : 'All'}
          </button>
        ))}
      </div>

      {loading && <PageLoader label="Loading your orders" />}

      {error && (
        <Alert
          tone="error"
          title="We couldn't load your orders."
          action={
            errorStatus === 404 && page > 1 ? (
              <Button variant="secondary" onClick={() => updateParams({ page: 1 })}>
                Go to first page
              </Button>
            ) : (
              <Button variant="secondary" onClick={reload}>
                Try again
              </Button>
            )
          }
        >
          {error}
        </Alert>
      )}

      {data && (
        <>
          <Table
            caption="My orders"
            columns={columns}
            rows={data.results}
            rowKey={(order) => order.id}
            emptyMessage={
              status ? (
                `You have no ${ORDER_STATUS_LABELS[status].toLowerCase()} orders.`
              ) : (
                <>
                  You haven't placed any orders yet. <Link to="/products">Start shopping</Link>
                </>
              )
            }
          />
          <Pagination
            page={page}
            pageSize={PAGE_SIZE}
            count={data.count}
            onPageChange={(nextPage) => updateParams({ page: nextPage })}
          />
        </>
      )}
    </div>
  )
}

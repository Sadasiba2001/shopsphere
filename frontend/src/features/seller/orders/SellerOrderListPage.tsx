import { useCallback } from 'react'
import { Link } from 'react-router-dom'

import { PageHeader } from '../../../components/common/PageHeader'
import { PageLoader } from '../../../components/common/PageLoader'
import { SortMenu } from '../../../components/common/SortMenu'
import { Alert } from '../../../components/ui/Alert'
import { Button } from '../../../components/ui/Button'
import { Pagination } from '../../../components/ui/Pagination'
import { Table, type TableColumn } from '../../../components/ui/Table'
import { useAsync } from '../../../hooks/useAsync'
import { useFilterParams } from '../../../hooks/useFilterParams'
import { listSellerOrders } from '../../../services/sellerOrderService'
import type { SellerOrder } from '../../../types'
import { formatCurrency } from '../../../utils/formatCurrency'
import { formatDate } from '../../../utils/formatDate'
import { parseOption, parseOrdering, parsePage } from '../../../utils/queryParams'
import { OrderStatusBadge } from '../../common/OrderStatusBadge'
import { ORDER_STATUS_LABELS, ORDER_STATUSES } from '../../common/orderStatus'
import { DATE_SORT_OPTIONS } from '../../common/sortOptions'

const PAGE_SIZE = 20

const columns: TableColumn<SellerOrder>[] = [
  {
    key: 'order',
    header: 'Order',
    render: (order) => (
      <>
        <Link to={`/seller/orders/${order.id}`} className="cell-primary">
          {order.order_number}
        </Link>
        <div className="cell-secondary">{order.delivery_address.full_name}</div>
      </>
    ),
  },
  { key: 'date', header: 'Placed', hideOn: 'mobile', render: (order) => formatDate(order.created_at) },
  {
    key: 'items',
    header: 'Your items',
    hideOn: 'tablet',
    render: (order) => order.items.reduce((total, item) => total + item.quantity, 0),
  },
  { key: 'total', header: 'Items total', render: (order) => formatCurrency(order.items_total) },
  { key: 'status', header: 'Status', render: (order) => <OrderStatusBadge status={order.status} /> },
  {
    key: 'actions',
    header: 'Actions',
    align: 'right',
    render: (order) => (
      <Link to={`/seller/orders/${order.id}`} className="btn btn-secondary">
        Manage
      </Link>
    ),
  },
]

export function SellerOrderListPage() {
  const { searchParams, updateParams } = useFilterParams()
  const page = parsePage(searchParams.get('page'))
  const ordering = parseOrdering(searchParams.get('ordering'), DATE_SORT_OPTIONS)
  const status = parseOption(searchParams.get('status'), ORDER_STATUSES)

  const loadOrders = useCallback(
    () => listSellerOrders({ status, ordering, page, pageSize: PAGE_SIZE }),
    [status, ordering, page],
  )
  const { data, error, errorStatus, loading, reload } = useAsync(loadOrders)

  return (
    <div>
      <PageHeader title="Orders" actions={<SortMenu label="Sort orders" options={DATE_SORT_OPTIONS} />} />

      <div className="tabs page-tabs" role="tablist" aria-label="Filter orders by item status">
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

      {loading && <PageLoader label="Loading orders" />}

      {error && (
        <Alert
          tone={errorStatus === 404 && page === 1 ? 'info' : 'error'}
          title={errorStatus === 404 && page === 1 ? 'Set up your shop first.' : "We couldn't load your orders."}
          action={
            errorStatus === 404 && page === 1 ? (
              <Link to="/seller/shop" className="btn btn-secondary">
                Go to my shop
              </Link>
            ) : errorStatus === 404 ? (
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
            caption="Orders"
            columns={columns}
            rows={data.results}
            rowKey={(order) => order.id}
            emptyMessage={
              status
                ? `No orders with ${ORDER_STATUS_LABELS[status].toLowerCase()} items.`
                : 'No orders for your shop yet.'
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

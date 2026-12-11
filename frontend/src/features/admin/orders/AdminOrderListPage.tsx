import { useCallback } from 'react'
import { Link } from 'react-router-dom'

import { FilterForm } from '../../../components/common/FilterForm'
import { PageHeader } from '../../../components/common/PageHeader'
import { PageLoader } from '../../../components/common/PageLoader'
import { Alert } from '../../../components/ui/Alert'
import { Button } from '../../../components/ui/Button'
import { Input, Select } from '../../../components/ui/Input'
import { Pagination } from '../../../components/ui/Pagination'
import { Table, type TableColumn } from '../../../components/ui/Table'
import { useAsync } from '../../../hooks/useAsync'
import { useFilterParams } from '../../../hooks/useFilterParams'
import { listAdminOrders } from '../../../services/adminOrderService'
import type { AdminOrder } from '../../../types'
import { formatCurrency } from '../../../utils/formatCurrency'
import { formatDate } from '../../../utils/formatDate'
import { formatName } from '../../../utils/formatName'
import { parseId, parseOption, parsePage, parseText } from '../../../utils/queryParams'
import { OrderPaymentBadge } from '../../common/PaymentBadges'
import { ORDER_PAYMENT_STATUS_LABELS, ORDER_PAYMENT_STATUSES } from '../../common/paymentStatus'
import { OrderStatusBadge } from '../../common/OrderStatusBadge'
import { ORDER_STATUS_LABELS, ORDER_STATUSES } from '../../common/orderStatus'
import { ShopFilterChip } from '../shared/ShopFilterChip'

const PAGE_SIZE = 20
const FILTER_KEYS = ['search', 'status', 'payment_status', 'customer']

const columns: TableColumn<AdminOrder>[] = [
  {
    key: 'order',
    header: 'Order',
    render: (order) => (
      <>
        <Link to={`/admin/orders/${order.id}`} className="cell-primary">
          {order.order_number}
        </Link>
        <div className="cell-secondary">{formatDate(order.created_at)}</div>
      </>
    ),
  },
  {
    key: 'customer',
    header: 'Customer',
    hideOn: 'mobile',
    render: (order) => (
      <>
        <div className="cell-primary">{formatName(order.customer)}</div>
        <div className="cell-secondary">{order.customer.email}</div>
      </>
    ),
  },
  {
    key: 'shops',
    header: 'Shops',
    hideOn: 'tablet',
    render: (order) => order.shops.map((shop) => shop.name).join(', '),
  },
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
      <Link to={`/admin/orders/${order.id}`} className="btn btn-secondary">
        View
      </Link>
    ),
  },
]

export function AdminOrderListPage() {
  const { searchParams, updateParams, clearParams } = useFilterParams()
  const page = parsePage(searchParams.get('page'))
  const status = parseOption(searchParams.get('status'), ORDER_STATUSES)
  const paymentStatus = parseOption(searchParams.get('payment_status'), ORDER_PAYMENT_STATUSES)
  const search = parseText(searchParams.get('search'))
  const customer = parseId(searchParams.get('customer'))
  const shop = parseId(searchParams.get('shop'))

  const loadOrders = useCallback(
    () => listAdminOrders({ status, paymentStatus, search, customer, shop, page, pageSize: PAGE_SIZE }),
    [status, paymentStatus, search, customer, shop, page],
  )
  const { data, error, errorStatus, loading, reload } = useAsync(loadOrders)
  const hasFilters = FILTER_KEYS.some((key) => searchParams.has(key))

  return (
    <div>
      <PageHeader title="Orders" />

      <FilterForm
        resetKey={searchParams.toString()}
        label="Filter orders"
        hasFilters={hasFilters}
        onApply={(values) => updateParams(Object.fromEntries(FILTER_KEYS.map((key) => [key, values[key]])))}
        onClear={() => clearParams(FILTER_KEYS)}
      >
        <Input label="Order number" name="search" defaultValue={search ?? ''} maxLength={32} placeholder="ORD-…" />
        <Select label="Status" name="status" defaultValue={status ?? ''}>
          <option value="">All statuses</option>
          {ORDER_STATUSES.map((option) => (
            <option key={option} value={option}>
              {ORDER_STATUS_LABELS[option]}
            </option>
          ))}
        </Select>
        <Select label="Payment" name="payment_status" defaultValue={paymentStatus ?? ''}>
          <option value="">Any payment status</option>
          {ORDER_PAYMENT_STATUSES.map((option) => (
            <option key={option} value={option}>
              {ORDER_PAYMENT_STATUS_LABELS[option]}
            </option>
          ))}
        </Select>
        <Input label="Customer ID" name="customer" type="number" min={1} defaultValue={customer ?? ''} />
      </FilterForm>

      {shop && (
        <div className="filter-chips">
          <ShopFilterChip shopId={shop} onClear={() => updateParams({ shop: null })} />
        </div>
      )}

      {loading && <PageLoader label="Loading orders" />}

      {error && (
        <Alert
          tone="error"
          title="We couldn't load the orders."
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
            caption="Orders"
            columns={columns}
            rows={data.results}
            rowKey={(order) => order.id}
            emptyMessage={hasFilters || shop ? 'No orders match these filters.' : 'No orders have been placed yet.'}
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

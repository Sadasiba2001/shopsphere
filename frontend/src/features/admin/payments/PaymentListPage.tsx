import { useCallback } from 'react'
import { Link } from 'react-router-dom'

import { FilterMenu } from '../../../components/common/FilterMenu'
import { LoadError } from '../../../components/common/LoadError'
import { PageHeader } from '../../../components/common/PageHeader'
import { PageLoader } from '../../../components/common/PageLoader'
import { SortMenu } from '../../../components/common/SortMenu'
import { Input, Select } from '../../../components/ui/Input'
import { Pagination } from '../../../components/ui/Pagination'
import { Table, type TableColumn } from '../../../components/ui/Table'
import { useAsync } from '../../../hooks/useAsync'
import { useFilterParams } from '../../../hooks/useFilterParams'
import { listAdminPayments } from '../../../services/adminPaymentService'
import type { AdminPayment } from '../../../types'
import { formatCurrency } from '../../../utils/formatCurrency'
import { formatDateTime } from '../../../utils/formatDate'
import { parseOption, parseOrdering, parsePage, parseText } from '../../../utils/queryParams'
import { PaymentStatusBadge } from '../../common/PaymentBadges'
import { PAYMENT_STATUS_LABELS, PAYMENT_STATUSES } from '../../common/paymentStatus'
import { AMOUNT_SORT_OPTIONS } from '../../common/sortOptions'

const PAGE_SIZE = 20
const FILTER_KEYS = ['search', 'order_number', 'status', 'date_from', 'date_to']

const columns: TableColumn<AdminPayment>[] = [
  {
    key: 'payment',
    header: 'Payment',
    render: (payment) => (
      <>
        <Link to={`/admin/payments/${payment.id}`} className="cell-primary">
          {payment.reference}
        </Link>
        <div className="cell-secondary">{formatDateTime(payment.created_at)}</div>
      </>
    ),
  },
  {
    key: 'order',
    header: 'Order',
    hideOn: 'mobile',
    render: (payment) => <Link to={`/admin/orders/${payment.order_id}`}>{payment.order_number}</Link>,
  },
  { key: 'customer', header: 'Customer', hideOn: 'tablet', render: (payment) => payment.customer.email },
  { key: 'amount', header: 'Amount', render: (payment) => formatCurrency(payment.amount) },
  { key: 'status', header: 'Status', render: (payment) => <PaymentStatusBadge status={payment.status} /> },
  {
    key: 'actions',
    header: 'Actions',
    align: 'right',
    render: (payment) => (
      <Link to={`/admin/payments/${payment.id}`} className="btn btn-secondary">
        View
      </Link>
    ),
  },
]

export function PaymentListPage() {
  const { searchParams, updateParams } = useFilterParams()
  const page = parsePage(searchParams.get('page'))
  const ordering = parseOrdering(searchParams.get('ordering'), AMOUNT_SORT_OPTIONS)
  const status = parseOption(searchParams.get('status'), PAYMENT_STATUSES)
  const search = parseText(searchParams.get('search'))
  const orderNumber = parseText(searchParams.get('order_number'))
  const dateFrom = parseText(searchParams.get('date_from'))
  const dateTo = parseText(searchParams.get('date_to'))

  const loadPayments = useCallback(
    () => listAdminPayments({ status, search, orderNumber, dateFrom, dateTo, ordering, page, pageSize: PAGE_SIZE }),
    [status, search, orderNumber, dateFrom, dateTo, ordering, page],
  )
  const { data, error, errorStatus, loading, reload } = useAsync(loadPayments)
  const hasFilters = FILTER_KEYS.some((key) => searchParams.has(key))

  return (
    <div>
      <PageHeader
        title="Payments"
        actions={
          <>
            <FilterMenu label="Filter payments" filterKeys={FILTER_KEYS}>
              <Input
                label="Payment reference"
                name="search"
                defaultValue={search ?? ''}
                maxLength={64}
                placeholder="PAY-… or pay_…"
              />
              <Input
                label="Order number"
                name="order_number"
                defaultValue={orderNumber ?? ''}
                maxLength={32}
                placeholder="ORD-…"
              />
              <Select label="Status" name="status" defaultValue={status ?? ''}>
                <option value="">All statuses</option>
                {PAYMENT_STATUSES.map((option) => (
                  <option key={option} value={option}>
                    {PAYMENT_STATUS_LABELS[option]}
                  </option>
                ))}
              </Select>
              <Input label="From" name="date_from" type="date" defaultValue={dateFrom ?? ''} />
              <Input label="To" name="date_to" type="date" defaultValue={dateTo ?? ''} />
            </FilterMenu>
            <SortMenu label="Sort payments" options={AMOUNT_SORT_OPTIONS} />
          </>
        }
      />

      {loading && <PageLoader label="Loading payments" />}

      {error && (
        <LoadError
          title="We couldn't load the payments."
          onRetry={reload}
          onFirstPage={errorStatus === 404 && page > 1 ? () => updateParams({ page: 1 }) : undefined}
        >
          {error}
        </LoadError>
      )}

      {data && (
        <>
          <Table
            caption="Payments"
            columns={columns}
            rows={data.results}
            rowKey={(payment) => payment.id}
            emptyMessage={hasFilters ? 'No payments match these filters.' : 'No payments have been made yet.'}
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

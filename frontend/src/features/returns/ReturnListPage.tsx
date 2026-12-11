import { useCallback } from 'react'
import { Link } from 'react-router-dom'

import { FilterMenu } from '../../components/common/FilterMenu'
import { LoadError } from '../../components/common/LoadError'
import { PageHeader } from '../../components/common/PageHeader'
import { PageLoader } from '../../components/common/PageLoader'
import { SortMenu } from '../../components/common/SortMenu'
import { Alert } from '../../components/ui/Alert'
import { Input, Select } from '../../components/ui/Input'
import { Pagination } from '../../components/ui/Pagination'
import { Table, type TableColumn } from '../../components/ui/Table'
import { useAsync } from '../../hooks/useAsync'
import { useFilterParams } from '../../hooks/useFilterParams'
import { listReturns, type ReturnScope } from '../../services/returnService'
import type { ReturnRequest } from '../../types'
import { formatCurrency } from '../../utils/formatCurrency'
import { formatDate } from '../../utils/formatDate'
import { parseOption, parseOrdering, parsePage, parseText } from '../../utils/queryParams'
import { orderItemName } from '../../utils/productOptions'
import { AMOUNT_SORT_OPTIONS } from '../common/sortOptions'
import { RETURN_SCOPES } from './returnScopes'
import { RETURN_REASON_LABELS, RETURN_STATUS_LABELS, RETURN_STATUSES } from './returnStatus'
import { ReturnStatusBadge } from './ReturnStatusBadge'

const PAGE_SIZE = 20
const FILTER_KEYS = ['status', 'search']

function columnsFor(listPath: string): TableColumn<ReturnRequest>[] {
  return [
    {
      key: 'return',
      header: 'Return',
      render: (request) => (
        <>
          <Link to={`${listPath}/${request.id}`} className="cell-primary">
            {request.reference}
          </Link>
          <div className="cell-secondary">
            {request.item.quantity} × {orderItemName(request.item)}
          </div>
        </>
      ),
    },
    { key: 'order', header: 'Order', hideOn: 'tablet', render: (request) => request.order.order_number },
    { key: 'reason', header: 'Reason', hideOn: 'tablet', render: (request) => RETURN_REASON_LABELS[request.reason] },
    { key: 'amount', header: 'Amount', hideOn: 'mobile', render: (request) => formatCurrency(request.refund_amount) },
    { key: 'date', header: 'Requested', hideOn: 'mobile', render: (request) => formatDate(request.created_at) },
    { key: 'status', header: 'Status', render: (request) => <ReturnStatusBadge status={request.status} /> },
  ]
}

export function ReturnListPage({ scope }: { scope: ReturnScope }) {
  const config = RETURN_SCOPES[scope]
  const { searchParams, updateParams } = useFilterParams()
  const page = parsePage(searchParams.get('page'))
  const ordering = parseOrdering(searchParams.get('ordering'), AMOUNT_SORT_OPTIONS)
  const status = parseOption(searchParams.get('status'), RETURN_STATUSES)
  const search = scope === 'admin' ? parseText(searchParams.get('search')) : undefined
  const loadReturns = useCallback(
    () => listReturns(scope, { status, search, ordering, page, pageSize: PAGE_SIZE }),
    [scope, status, search, ordering, page],
  )
  const { data, error, errorStatus, loading, reload } = useAsync(loadReturns)
  const hasFilters = Boolean(status || search)
  const shopMissing = scope === 'seller' && errorStatus === 404 && page === 1

  return (
    <div className="stack">
      <PageHeader
        title={config.title}
        actions={
          <>
            <FilterMenu label="Filter returns" filterKeys={FILTER_KEYS}>
              {scope === 'admin' && (
                <Input
                  label="Search"
                  name="search"
                  defaultValue={search ?? ''}
                  maxLength={40}
                  placeholder="Return or order number"
                />
              )}
              <Select label="Status" name="status" defaultValue={status ?? ''}>
                <option value="">All statuses</option>
                {RETURN_STATUSES.map((option) => (
                  <option key={option} value={option}>
                    {RETURN_STATUS_LABELS[option]}
                  </option>
                ))}
              </Select>
            </FilterMenu>
            <SortMenu label="Sort returns" options={AMOUNT_SORT_OPTIONS} />
          </>
        }
      />
      {loading && <PageLoader label="Loading returns" />}
      {shopMissing && (
        <Alert
          tone="info"
          title="Set up your shop first."
          action={
            <Link to="/seller/shop" className="btn btn-secondary">
              Go to my shop
            </Link>
          }
        >
          {error}
        </Alert>
      )}
      {error && !shopMissing && (
        <LoadError
          title="We couldn't load the returns."
          onRetry={reload}
          onFirstPage={errorStatus === 404 ? () => updateParams({ page: 1 }) : undefined}
        >
          {error}
        </LoadError>
      )}
      {data && (
        <>
          <Table
            caption={config.title}
            columns={columnsFor(config.listPath)}
            rows={data.results}
            rowKey={(request) => request.id}
            emptyMessage={hasFilters ? 'No returns match these filters.' : config.emptyMessage}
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

import { useCallback, useState } from 'react'
import { Link, useParams } from 'react-router-dom'

import { FilterMenu } from '../../../components/common/FilterMenu'
import { NotFound } from '../../../components/common/NotFound'
import { PageHeader } from '../../../components/common/PageHeader'
import { PageLoader } from '../../../components/common/PageLoader'
import { SortMenu } from '../../../components/common/SortMenu'
import { Alert } from '../../../components/ui/Alert'
import { Button } from '../../../components/ui/Button'
import { Pagination } from '../../../components/ui/Pagination'
import { Table } from '../../../components/ui/Table'
import { useAsync } from '../../../hooks/useAsync'
import { useFilterParams } from '../../../hooks/useFilterParams'
import {
  getInventory,
  listProductMovements,
  type StockAdjustmentResult,
} from '../../../services/adminInventoryService'
import { formatDateTime } from '../../../utils/formatDate'
import { inventoryOptionLabel } from '../../../utils/productOptions'
import { parseId, parseOption, parseOrdering, parsePage } from '../../../utils/queryParams'
import { ActiveBadge, StockBadge } from '../../common/StatusBadges'
import { DATE_SORT_OPTIONS } from '../../common/sortOptions'
import { AdjustStockDialog } from './AdjustStockDialog'
import { MovementFilterFields } from '../../common/MovementFilterFields'
import { movementColumns } from './movementColumns'
import { DATE_PATTERN, MOVEMENT_TYPES, movementDateErrors, movementDateRange } from '../../common/movementTypes'

const PAGE_SIZE = 20
const FILTER_KEYS = ['movement_type', 'date_from', 'date_to']
const columns = movementColumns({ showProduct: false })

function ProductMovements({ productId, variantId }: { productId: number; variantId: number }) {
  const { searchParams, updateParams } = useFilterParams()
  const page = parsePage(searchParams.get('page'))
  const ordering = parseOrdering(searchParams.get('ordering'), DATE_SORT_OPTIONS)
  const movementType = parseOption(searchParams.get('movement_type'), MOVEMENT_TYPES)
  const rawFrom = searchParams.get('date_from')
  const rawTo = searchParams.get('date_to')
  const { dateFrom, dateTo } = movementDateRange(
    rawFrom && DATE_PATTERN.test(rawFrom) ? rawFrom : undefined,
    rawTo && DATE_PATTERN.test(rawTo) ? rawTo : undefined,
  )

  const loadMovements = useCallback(
    () => listProductMovements(productId, { movementType, dateFrom, dateTo, ordering, page, pageSize: PAGE_SIZE }, variantId),
    [productId, variantId, movementType, dateFrom, dateTo, ordering, page],
  )
  const { data, error, errorStatus, loading, reload } = useAsync(loadMovements)
  const hasFilters = FILTER_KEYS.some((key) => searchParams.has(key))

  return (
    <section className="card">
      <div className="card-header">
        <h2 className="card-title">Stock history</h2>
        <div className="page-actions">
          <FilterMenu label="Filter stock history" filterKeys={FILTER_KEYS} validate={movementDateErrors}>
            {(errors) => (
              <MovementFilterFields
                movementType={movementType}
                dateFrom={rawFrom ?? undefined}
                dateTo={rawTo ?? undefined}
                dateError={errors.date_to}
              />
            )}
          </FilterMenu>
          <SortMenu label="Sort stock history" options={DATE_SORT_OPTIONS} />
        </div>
      </div>
      {loading && <PageLoader label="Loading stock history" />}
      {error && (
        <Alert
          tone="error"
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
            caption="Stock history"
            columns={columns}
            rows={data.results}
            rowKey={(movement) => movement.id}
            emptyMessage={hasFilters ? 'No stock movements match these filters.' : 'No stock movements yet.'}
          />
          <Pagination
            page={page}
            pageSize={PAGE_SIZE}
            count={data.count}
            onPageChange={(nextPage) => updateParams({ page: nextPage })}
          />
        </>
      )}
    </section>
  )
}

function InventoryDetail({ productId, variantId }: { productId: number; variantId?: number }) {
  const loadInventory = useCallback(() => getInventory(productId, variantId), [productId, variantId])
  const { data: inventory, error, errorStatus, loading, reload, setData } = useAsync(loadInventory)
  const [adjusting, setAdjusting] = useState(false)
  const [feedback, setFeedback] = useState<string | null>(null)
  const [refreshKey, setRefreshKey] = useState(0)

  if (loading) {
    return <PageLoader label="Loading inventory" />
  }

  if (errorStatus === 404) {
    return (
      <NotFound
        title="Inventory not found"
        message={error ?? undefined}
        backTo="/admin/inventory"
        backLabel="Back to inventory"
      />
    )
  }

  if (error || !inventory) {
    return (
      <Alert
        tone="error"
        title="We couldn't load this inventory."
        action={
          errorStatus === 400 ? (
            <Link to={`/admin/products/${productId}`} className="btn btn-secondary">
              View product
            </Link>
          ) : (
            <Button variant="secondary" onClick={reload}>
              Try again
            </Button>
          )
        }
      >
        {error}
      </Alert>
    )
  }

  const handleAdjusted = (result: StockAdjustmentResult) => {
    setData(result.inventory)
    setAdjusting(false)
    setFeedback(`${result.message} Stock is now ${result.inventory.available_quantity}.`)
    setRefreshKey((current) => current + 1)
  }

  const label = inventoryOptionLabel(inventory)

  return (
    <div className="stack">
      <PageHeader
        breadcrumbs={
          <>
            <Link to="/admin/inventory">Inventory</Link>
            <span aria-hidden="true">/</span>
            <span aria-current="page">{inventory.product.name}</span>
          </>
        }
        title={inventory.product.name}
        badge={<StockBadge quantity={inventory.available_quantity} isLow={inventory.is_low_stock} />}
        description={[`SKU ${inventory.product.sku}`, label, inventory.shop.name].filter(Boolean).join(' · ')}
        actions={
          <>
            <Link to={`/admin/products/${inventory.product.id}`} className="btn btn-secondary">
              View product
            </Link>
            <Button onClick={() => setAdjusting(true)}>Adjust stock</Button>
          </>
        }
      />

      {feedback && (
        <Alert tone="success" onDismiss={() => setFeedback(null)}>
          {feedback}
        </Alert>
      )}

      <section className="grid stat-grid" aria-label="Stock summary">
        <div className="card stat-card">
          <div>
            <p className="stat-label">Available</p>
            <p className="stat-value">{inventory.available_quantity}</p>
          </div>
        </div>
        <div className="card stat-card">
          <div>
            <p className="stat-label">Low-stock alert at</p>
            <p className="stat-value">{inventory.low_stock_threshold}</p>
          </div>
        </div>
        <div className="card stat-card">
          <div>
            <p className="stat-label">Product</p>
            <p className="stat-value">
              <ActiveBadge active={inventory.product.is_active} />
            </p>
          </div>
        </div>
        <div className="card stat-card">
          <div>
            <p className="stat-label">Last updated</p>
            <p>{formatDateTime(inventory.updated_at)}</p>
          </div>
        </div>
      </section>

      <p className="helper-text">
        The low-stock alert level is set by the seller. Admins can correct the stock count with an adjustment, which is
        recorded below.
      </p>

      <ProductMovements key={refreshKey} productId={inventory.product.id} variantId={inventory.variant.id} />

      {adjusting && (
        <AdjustStockDialog inventory={inventory} onAdjusted={handleAdjusted} onClose={() => setAdjusting(false)} />
      )}
    </div>
  )
}

export function InventoryDetailPage() {
  const { productId, variantId } = useParams()
  const id = parseId(productId)
  const optionId = parseId(variantId)
  if (!id) {
    return <NotFound title="Inventory not found" backTo="/admin/inventory" backLabel="Back to inventory" />
  }
  return <InventoryDetail key={`${id}-${optionId}`} productId={id} variantId={optionId} />
}

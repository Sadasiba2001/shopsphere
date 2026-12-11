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
import { getMyInventory, listMyMovements, type StockChangeResult } from '../../../services/sellerInventoryService'
import type { Inventory, Shop } from '../../../types'
import { formatDateTime } from '../../../utils/formatDate'
import { inventoryOptionLabel } from '../../../utils/productOptions'
import { parseId, parseOption, parseOrdering, parsePage } from '../../../utils/queryParams'
import { MovementFilterFields } from '../../common/MovementFilterFields'
import { DATE_PATTERN, MOVEMENT_TYPES, movementDateErrors, movementDateRange } from '../../common/movementTypes'
import { ActiveBadge, StockBadge } from '../../common/StatusBadges'
import { DATE_SORT_OPTIONS } from '../../common/sortOptions'
import { SellingLockedNotice } from '../shop/SellingLockedNotice'
import { ShopRequired } from '../shop/ShopRequired'
import { sellerMovementColumns } from './sellerMovementColumns'
import { StockChangeDialog } from './StockChangeDialog'
import { ThresholdDialog } from './ThresholdDialog'

const PAGE_SIZE = 20
const FILTER_KEYS = ['movement_type', 'date_from', 'date_to']

function StockHistory({ productId, variantId }: { productId: number; variantId: number }) {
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
    () => listMyMovements(productId, { movementType, dateFrom, dateTo, ordering, page, pageSize: PAGE_SIZE }, variantId),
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
            columns={sellerMovementColumns}
            rows={data.results}
            rowKey={(movement) => movement.id}
            emptyMessage={hasFilters ? 'No stock changes match these filters.' : 'No stock changes yet.'}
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

function InventoryDetail({ productId, variantId, shop }: { productId: number; variantId?: number; shop: Shop }) {
  const loadInventory = useCallback(() => getMyInventory(productId, variantId), [productId, variantId])
  const { data: inventory, error, errorStatus, loading, reload, setData } = useAsync(loadInventory)
  const [updating, setUpdating] = useState(false)
  const [editingThreshold, setEditingThreshold] = useState(false)
  const [feedback, setFeedback] = useState<string | null>(null)
  const [historyKey, setHistoryKey] = useState(0)

  if (loading) {
    return <PageLoader label="Loading stock" />
  }

  if (errorStatus === 404) {
    return (
      <NotFound
        title="Product not found"
        message={error ?? undefined}
        backTo="/seller/inventory"
        backLabel="Back to stock levels"
      />
    )
  }

  if (error || !inventory) {
    return (
      <Alert
        tone="error"
        title="We couldn't load this product's stock."
        action={
          errorStatus === 400 ? (
            <Link to={`/seller/products/${productId}`} className="btn btn-secondary">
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

  const handleStockChanged = (result: StockChangeResult) => {
    setData(result.inventory)
    setUpdating(false)
    setFeedback(`${result.message} Stock is now ${result.inventory.available_quantity}.`)
    setHistoryKey((current) => current + 1)
  }

  const handleThresholdSaved = (result: { inventory: Inventory; message: string }) => {
    setData(result.inventory)
    setEditingThreshold(false)
    setFeedback(result.message)
  }

  const label = inventoryOptionLabel(inventory)

  return (
    <div className="stack">
      <PageHeader
        breadcrumbs={
          <>
            <Link to="/seller/inventory">Stock levels</Link>
            <span aria-hidden="true">/</span>
            <span aria-current="page">{inventory.product.name}</span>
          </>
        }
        title={inventory.product.name}
        badge={<StockBadge quantity={inventory.available_quantity} isLow={inventory.is_low_stock} />}
        description={[`SKU ${inventory.product.sku}`, label].filter(Boolean).join(' · ')}
        actions={
          <>
            <Link to={`/seller/products/${inventory.product.id}`} className="btn btn-secondary">
              View product
            </Link>
            {shop.can_sell && <Button onClick={() => setUpdating(true)}>Update stock</Button>}
          </>
        }
      />

      <SellingLockedNotice shop={shop} />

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
          {shop.can_sell && (
            <Button variant="secondary" onClick={() => setEditingThreshold(true)}>
              Change
            </Button>
          )}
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

      <StockHistory key={historyKey} productId={inventory.product.id} variantId={inventory.variant.id} />

      {updating && (
        <StockChangeDialog inventory={inventory} onChanged={handleStockChanged} onClose={() => setUpdating(false)} />
      )}
      {editingThreshold && (
        <ThresholdDialog
          inventory={inventory}
          onSaved={handleThresholdSaved}
          onClose={() => setEditingThreshold(false)}
        />
      )}
    </div>
  )
}

export function SellerInventoryDetailPage() {
  const { productId, variantId } = useParams()
  const id = parseId(productId)
  const optionId = parseId(variantId)
  if (!id) {
    return <NotFound title="Product not found" backTo="/seller/inventory" backLabel="Back to stock levels" />
  }
  return <ShopRequired>{(shop) => <InventoryDetail key={`${id}-${optionId}`} productId={id} variantId={optionId} shop={shop} />}</ShopRequired>
}

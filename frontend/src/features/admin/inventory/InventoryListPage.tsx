import { useCallback, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'

import { CategoryFilterSelect } from '../../../components/common/CategoryFilterSelect'
import { FilterMenu } from '../../../components/common/FilterMenu'
import { PageHeader } from '../../../components/common/PageHeader'
import { PageLoader } from '../../../components/common/PageLoader'
import { SortMenu } from '../../../components/common/SortMenu'
import { Alert } from '../../../components/ui/Alert'
import { Button } from '../../../components/ui/Button'
import { Input } from '../../../components/ui/Input'
import { Pagination } from '../../../components/ui/Pagination'
import { Table, type TableColumn } from '../../../components/ui/Table'
import { useAsync } from '../../../hooks/useAsync'
import { useFilterParams } from '../../../hooks/useFilterParams'
import { listInventory, listLowStock, type StockAdjustmentResult } from '../../../services/adminInventoryService'
import type { AdminInventory } from '../../../types'
import { adminCategoryLabel } from '../../../utils/categoryTree'
import { formatDate } from '../../../utils/formatDate'
import { inventoryPath, withOption } from '../../../utils/productOptions'
import { parseId, parseOrdering, parsePage, parseText } from '../../../utils/queryParams'
import { INVENTORY_SORT_OPTIONS, LOW_STOCK_SORT_OPTIONS } from '../../common/sortOptions'
import { ShopFilterChip } from '../shared/ShopFilterChip'
import { InventoryOptionLine } from '../../common/InventoryOptionLine'
import { ActiveBadge, StockBadge } from '../../common/StatusBadges'
import { useCategoryOptions } from '../shared/useCategoryOptions'
import { AdjustStockDialog } from './AdjustStockDialog'

const PAGE_SIZE = 20
const FILTER_KEYS = ['search', 'category']

const STOCK_TABS: { mode: InventoryListPageProps['mode']; label: string; path: string }[] = [
  { mode: 'all', label: 'All stock', path: '/admin/inventory' },
  { mode: 'low', label: 'Low stock', path: '/admin/inventory/low-stock' },
]

interface InventoryListPageProps {
  mode: 'all' | 'low'
}

export function InventoryListPage({ mode }: InventoryListPageProps) {
  const navigate = useNavigate()
  const { searchParams, updateParams } = useFilterParams()
  const { categories } = useCategoryOptions()
  const page = parsePage(searchParams.get('page'))
  const sortOptions = mode === 'low' ? LOW_STOCK_SORT_OPTIONS : INVENTORY_SORT_OPTIONS
  const ordering = parseOrdering(searchParams.get('ordering'), sortOptions)
  const search = parseText(searchParams.get('search'))
  const category = parseId(searchParams.get('category'))
  const shop = parseId(searchParams.get('shop'))

  const loadInventory = useCallback(() => {
    const params = { search, category, shop, ordering, page, pageSize: PAGE_SIZE }
    return mode === 'low' ? listLowStock(params) : listInventory(params)
  }, [mode, search, category, shop, ordering, page])
  const { data, error, errorStatus, loading, reload } = useAsync(loadInventory)

  const [adjusting, setAdjusting] = useState<AdminInventory | null>(null)
  const [feedback, setFeedback] = useState<string | null>(null)

  const handleAdjusted = (result: StockAdjustmentResult) => {
    setAdjusting(null)
    setFeedback(
      `${result.message} ${withOption(result.inventory.product.name, result.inventory.variant)} now has ${result.inventory.available_quantity} in stock.`,
    )
    reload()
  }

  const columns: TableColumn<AdminInventory>[] = [
    {
      key: 'product',
      header: 'Product',
      render: (inventory) => (
        <>
          <Link to={inventoryPath('/admin', inventory)} className="cell-primary">
            {inventory.product.name}
          </Link>
          <InventoryOptionLine inventory={inventory} />
        </>
      ),
    },
    {
      key: 'shop',
      header: 'Shop',
      hideOn: 'mobile',
      render: (inventory) => <Link to={`/admin/shops/${inventory.shop.id}`}>{inventory.shop.name}</Link>,
    },
    {
      key: 'available',
      header: 'Available',
      align: 'right',
      render: (inventory) => <span className="cell-primary">{inventory.available_quantity}</span>,
    },
    {
      key: 'threshold',
      header: 'Low-stock alert at',
      align: 'right',
      hideOn: 'tablet',
      render: (inventory) => inventory.low_stock_threshold,
    },
    {
      key: 'status',
      header: 'Stock status',
      render: (inventory) => <StockBadge quantity={inventory.available_quantity} isLow={inventory.is_low_stock} />,
    },
    {
      key: 'product-status',
      header: 'Product',
      hideOn: 'tablet',
      render: (inventory) => <ActiveBadge active={inventory.product.is_active} />,
    },
    {
      key: 'updated',
      header: 'Updated',
      hideOn: 'tablet',
      render: (inventory) => <span className="text-nowrap">{formatDate(inventory.updated_at)}</span>,
    },
    {
      key: 'actions',
      header: 'Actions',
      align: 'right',
      render: (inventory) => (
        <div className="table-actions">
          <Button variant="secondary" onClick={() => setAdjusting(inventory)}>
            Adjust
          </Button>
          <Link to={inventoryPath('/admin', inventory)} className="btn btn-secondary hide-mobile">
            History
          </Link>
        </div>
      ),
    },
  ]

  const hasFilters = FILTER_KEYS.some((key) => searchParams.has(key))

  return (
    <div>
      <PageHeader
        title={mode === 'low' ? 'Low stock' : 'Inventory'}
        actions={
          <>
            <FilterMenu label="Filter inventory" filterKeys={FILTER_KEYS}>
              <Input
                label="Search"
                name="search"
                type="search"
                defaultValue={search ?? ''}
                placeholder="Product name or SKU"
                maxLength={100}
              />
              <CategoryFilterSelect categories={categories} value={category} label={adminCategoryLabel} />
            </FilterMenu>
            <SortMenu label="Sort inventory" options={sortOptions} />
            <Link to="/admin/inventory/movements" className="btn btn-secondary">
              Stock movements
            </Link>
          </>
        }
      />

      <div className="tabs page-tabs" role="tablist" aria-label="Choose which stock to show">
        {STOCK_TABS.map((tab) => (
          <button
            key={tab.mode}
            type="button"
            role="tab"
            className="tab"
            aria-selected={mode === tab.mode}
            onClick={() => navigate(tab.path)}
          >
            {tab.label}
          </button>
        ))}
      </div>


      {shop && (
        <div className="filter-chips">
          <ShopFilterChip shopId={shop} onClear={() => updateParams({ shop: null })} />
        </div>
      )}

      {feedback && (
        <div className="filter-chips">
          <Alert tone="success" onDismiss={() => setFeedback(null)}>
            {feedback}
          </Alert>
        </div>
      )}

      {loading && <PageLoader label="Loading inventory" />}

      {error && (
        <Alert
          tone="error"
          title="We couldn't load the inventory."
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
            caption={mode === 'low' ? 'Low-stock products' : 'Inventory'}
            columns={columns}
            rows={data.results}
            rowKey={(inventory) => inventory.variant.id}
            emptyMessage={
              hasFilters || shop
                ? 'No inventory matches these filters.'
                : mode === 'low'
                  ? 'No products are low on stock.'
                  : 'No products have inventory yet.'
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

      {adjusting && (
        <AdjustStockDialog inventory={adjusting} onAdjusted={handleAdjusted} onClose={() => setAdjusting(null)} />
      )}
    </div>
  )
}

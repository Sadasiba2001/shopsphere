import { useCallback, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'

import { CategoryFilterSelect } from '../../../components/common/CategoryFilterSelect'
import { FilterMenu } from '../../../components/common/FilterMenu'
import { PageHeader } from '../../../components/common/PageHeader'
import { PageLoader } from '../../../components/common/PageLoader'
import { SortMenu } from '../../../components/common/SortMenu'
import { RowActionsMenu, type RowAction } from '../../../components/common/RowActionsMenu'
import { Alert } from '../../../components/ui/Alert'
import { Button } from '../../../components/ui/Button'
import { Input } from '../../../components/ui/Input'
import { Pagination } from '../../../components/ui/Pagination'
import { Table, type TableColumn } from '../../../components/ui/Table'
import { useAsync } from '../../../hooks/useAsync'
import { useFilterParams } from '../../../hooks/useFilterParams'
import { listMyInventory, listMyLowStock, type StockChangeResult } from '../../../services/sellerInventoryService'
import type { Inventory, Shop } from '../../../types'
import { formatDate } from '../../../utils/formatDate'
import { inventoryPath, withOption } from '../../../utils/productOptions'
import { parseId, parseOrdering, parsePage, parseText } from '../../../utils/queryParams'
import { InventoryOptionLine } from '../../common/InventoryOptionLine'
import { ActiveBadge, StockBadge } from '../../common/StatusBadges'
import { INVENTORY_SORT_OPTIONS, LOW_STOCK_SORT_OPTIONS } from '../../common/sortOptions'
import { useActiveCategories } from '../../common/useActiveCategories'
import { SellingLockedNotice } from '../shop/SellingLockedNotice'
import { ShopRequired } from '../shop/ShopRequired'
import { StockChangeDialog } from './StockChangeDialog'

const PAGE_SIZE = 20
const FILTER_KEYS = ['search', 'category']

const STOCK_TABS: { mode: InventoryListProps['mode']; label: string; path: string }[] = [
  { mode: 'all', label: 'All stock', path: '/seller/inventory' },
  { mode: 'low', label: 'Low stock', path: '/seller/inventory/low-stock' },
]

interface InventoryListProps {
  mode: 'all' | 'low'
  shop: Shop
}

function InventoryList({ mode, shop }: InventoryListProps) {
  const navigate = useNavigate()
  const { searchParams, updateParams } = useFilterParams()
  const { categories } = useActiveCategories()
  const page = parsePage(searchParams.get('page'))
  const sortOptions = mode === 'low' ? LOW_STOCK_SORT_OPTIONS : INVENTORY_SORT_OPTIONS
  const ordering = parseOrdering(searchParams.get('ordering'), sortOptions)
  const search = parseText(searchParams.get('search'))
  const category = parseId(searchParams.get('category'))

  const loadInventory = useCallback(() => {
    const params = { search, category, ordering, page, pageSize: PAGE_SIZE }
    return mode === 'low' ? listMyLowStock(params) : listMyInventory(params)
  }, [mode, search, category, ordering, page])
  const { data, error, errorStatus, loading, reload } = useAsync(loadInventory)
  const [updating, setUpdating] = useState<Inventory | null>(null)
  const [feedback, setFeedback] = useState<string | null>(null)

  const handleChanged = (result: StockChangeResult) => {
    setUpdating(null)
    setFeedback(`${result.message} ${withOption(result.inventory.product.name, result.inventory.variant)} now has ${result.inventory.available_quantity} in stock.`)
    reload()
  }

  const rowActions = (inventory: Inventory): RowAction[] => {
    const history: RowAction = {
      label: 'History',
      icon: 'history',
      onSelect: () => navigate(inventoryPath('/seller', inventory)),
    }
    return shop.can_sell
      ? [{ label: 'Update stock', icon: 'edit', onSelect: () => setUpdating(inventory) }, history]
      : [history]
  }

  const columns: TableColumn<Inventory>[] = [
    {
      key: 'product',
      header: 'Product',
      render: (inventory) => (
        <>
          <Link to={inventoryPath('/seller', inventory)} className="cell-primary">
            {inventory.product.name}
          </Link>
          <InventoryOptionLine inventory={inventory} />
        </>
      ),
    },
    {
      key: 'available',
      header: 'Available',
      align: 'right',
      render: (inventory) => <span className="cell-primary">{inventory.available_quantity}</span>,
    },
    {
      key: 'threshold',
      header: 'Alert at',
      align: 'right',
      hideOn: 'mobile',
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
      render: (inventory) => formatDate(inventory.updated_at),
    },
    {
      key: 'actions',
      header: 'Actions',
      align: 'right',
      render: (inventory) => (
        <RowActionsMenu label={`Actions for ${inventory.product.name}`} actions={rowActions(inventory)} />
      ),
    },
  ]

  const hasFilters = FILTER_KEYS.some((key) => searchParams.has(key))

  return (
    <div className="stack">
      <PageHeader
        title={mode === 'low' ? 'Low stock' : 'Stock levels'}
        actions={
          <>
            <FilterMenu label="Filter stock" filterKeys={FILTER_KEYS}>
              <Input
                label="Search"
                name="search"
                type="search"
                defaultValue={search ?? ''}
                placeholder="Product name or SKU"
                maxLength={100}
              />
              <CategoryFilterSelect categories={categories} value={category} />
            </FilterMenu>
            <SortMenu label="Sort stock" options={sortOptions} />
          </>
        }
      />

      <div className="tabs" role="tablist" aria-label="Choose which stock to show">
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

      <SellingLockedNotice shop={shop} />

      {feedback && (
        <Alert tone="success" onDismiss={() => setFeedback(null)}>
          {feedback}
        </Alert>
      )}

      <div>

        {loading && <PageLoader label="Loading stock" />}

        {error && (
          <Alert
            tone="error"
            title="We couldn't load your stock."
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
              caption={mode === 'low' ? 'Low-stock products' : 'Stock levels'}
              columns={columns}
              rows={data.results}
              rowKey={(inventory) => inventory.variant.id}
              emptyMessage={
                hasFilters
                  ? 'No products match these filters.'
                  : mode === 'low'
                    ? 'Nothing is low on stock. Nice work.'
                    : 'Add a product to start tracking stock.'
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

      {updating && (
        <StockChangeDialog inventory={updating} onChanged={handleChanged} onClose={() => setUpdating(null)} />
      )}
    </div>
  )
}

export function SellerInventoryListPage({ mode }: { mode: 'all' | 'low' }) {
  return <ShopRequired>{(shop) => <InventoryList mode={mode} shop={shop} />}</ShopRequired>
}

import { useCallback, useState } from 'react'
import { Link } from 'react-router-dom'

import { Icon } from '../../../components/common/Icon'
import { PageHeader } from '../../../components/common/PageHeader'
import { PageLoader } from '../../../components/common/PageLoader'
import { Alert } from '../../../components/ui/Alert'
import { Button } from '../../../components/ui/Button'
import { Pagination } from '../../../components/ui/Pagination'
import { Table, type TableColumn } from '../../../components/ui/Table'
import { useAsync } from '../../../hooks/useAsync'
import { useFilterParams } from '../../../hooks/useFilterParams'
import { listProducts } from '../../../services/adminProductService'
import type { AdminProduct } from '../../../types'
import { adminCategoryLabel, UNASSIGNED_LABEL } from '../../../utils/categoryTree'
import { parseBoolean, parseId, parseOption, parsePage, parseText } from '../../../utils/queryParams'
import { ShopFilterChip } from '../shared/ShopFilterChip'
import { ORDERING_OPTIONS, PRICE_PATTERN, PRODUCT_FILTER_KEYS } from '../../common/productFilters'
import { parseProductStatus, productStatusValue } from '../../common/productStatus'
import { ProductStatusBadge } from '../../common/ProductStatusBadge'
import { StockBadge } from '../../common/StatusBadges'
import { useCategoryOptions } from '../shared/useCategoryOptions'
import { ProductFilterMenu } from '../../common/ProductFilterMenu'
import { ProductPrice } from '../../common/ProductPrice'
import { ProductSortMenu } from '../../common/ProductSortMenu'
import { ProductThumb } from '../../common/ProductThumb'
import { AdminProductCard } from './AdminProductCard'
import { loadProductStats, type StatFilter, type ViewMode } from './productListOptions'
import { ProductStats } from './ProductStats'
import { ProductViewToggle } from './ProductViewToggle'

const PAGE_SIZE = 20
const ORDERINGS = ORDERING_OPTIONS.map((option) => option.value)
const VIEW_STORAGE_KEY = 'shopsphere.admin.products.view'

function initialView(): ViewMode {
  try {
    return window.localStorage.getItem(VIEW_STORAGE_KEY) === 'grid' ? 'grid' : 'list'
  } catch {
    return 'list'
  }
}

const columns: TableColumn<AdminProduct>[] = [
  {
    key: 'product',
    header: 'Product',
    render: (product) => (
      <div className="product-cell">
        <ProductThumb src={product.main_thumbnail} alt="" />
        <div>
          <Link to={`/admin/products/${product.id}`} className="cell-primary">
            {product.name}
          </Link>
          <div className="cell-secondary">SKU {product.sku}</div>
        </div>
      </div>
    ),
  },
  {
    key: 'shop',
    header: 'Shop',
    hideOn: 'mobile',
    render: (product) => <Link to={`/admin/shops/${product.shop.id}`}>{product.shop.name}</Link>,
  },
  {
    key: 'category',
    header: 'Category',
    hideOn: 'tablet',
    render: (product) => product.category?.name ?? UNASSIGNED_LABEL,
  },
  {
    key: 'price',
    header: 'Price',
    align: 'right',
    hideOn: 'mobile',
    render: (product) => <ProductPrice product={product} />,
  },
  {
    key: 'stock',
    header: 'Stock',
    hideOn: 'tablet',
    render: (product) => (
      <>
        <StockBadge quantity={product.available_quantity} />
        <div className="cell-secondary">{product.available_quantity} available</div>
      </>
    ),
  },
  {
    key: 'status',
    header: 'Status',
    render: (product) => <ProductStatusBadge product={product} />,
  },
  {
    key: 'actions',
    header: 'Actions',
    align: 'right',
    render: (product) => (
      <Link to={`/admin/products/${product.id}`} className="btn btn-secondary">
        View
      </Link>
    ),
  },
]

const STAT_FILTERS: Record<StatFilter, { is_active: string | null; in_stock: string | null }> = {
  all: { is_active: null, in_stock: null },
  active: { is_active: 'true', in_stock: null },
  inactive: { is_active: 'false', in_stock: null },
  out_of_stock: { is_active: null, in_stock: 'false' },
}

function selectedStat(isActive: boolean | undefined, inStock: boolean | undefined): StatFilter | null {
  if (inStock === undefined) {
    if (isActive === undefined) return 'all'
    return isActive ? 'active' : 'inactive'
  }
  return inStock === false && isActive === undefined ? 'out_of_stock' : null
}

interface EmptyStateProps {
  filtered: boolean
  onClear: (() => void) | null
}

function ProductsEmptyState({ filtered, onClear }: EmptyStateProps) {
  return (
    <div className="card products-empty">
      <span className="products-empty-icon" aria-hidden="true">
        <Icon name={filtered ? 'search' : 'package'} size={28} />
      </span>
      {filtered ? (
        <>
          <h2 className="products-empty-title">No products match these filters</h2>
          <p className="products-empty-text">Try different filters, or clear them to see every product.</p>
          {onClear && (
            <div className="products-empty-actions">
              <Button variant="secondary" onClick={onClear}>
                Clear filters
              </Button>
            </div>
          )}
        </>
      ) : (
        <>
          <h2 className="products-empty-title">No products listed yet</h2>
          <p className="products-empty-text">
            Sellers haven’t listed any products on ShopSphere yet. Sellers add products from their own dashboard once
            their shop is approved, and they’ll appear here for you to review, deactivate and monitor stock.
          </p>
          <div className="products-empty-actions">
            <Link to="/admin/shops/pending" className="btn btn-primary">
              <Icon name="clock" size={18} />
              Review pending shops
            </Link>
            <Link to="/admin/categories" className="btn btn-secondary">
              <Icon name="tag" size={18} />
              Manage categories
            </Link>
          </div>
        </>
      )}
    </div>
  )
}

export function ProductListPage() {
  const { searchParams, updateParams, clearParams } = useFilterParams()
  const { categories } = useCategoryOptions()
  const { data: stats } = useAsync(loadProductStats)
  const [view, setView] = useState<ViewMode>(initialView)

  const page = parsePage(searchParams.get('page'))
  const search = parseText(searchParams.get('search'))
  const category = parseId(searchParams.get('category'))
  const shop = parseId(searchParams.get('shop'))
  const brand = parseText(searchParams.get('brand'))
  const { isActive, archived } = parseProductStatus(searchParams.get('is_active'))
  const inStock = parseBoolean(searchParams.get('in_stock'))
  const minPrice = parseText(searchParams.get('min_price'))
  const maxPrice = parseText(searchParams.get('max_price'))
  const ordering = parseOption(searchParams.get('ordering'), ORDERINGS)
  const validMinPrice = minPrice && PRICE_PATTERN.test(minPrice) ? minPrice : undefined
  const validMaxPrice = maxPrice && PRICE_PATTERN.test(maxPrice) ? maxPrice : undefined
  const priceRangeInvalid =
    validMinPrice !== undefined && validMaxPrice !== undefined && Number(validMinPrice) > Number(validMaxPrice)

  const loadProducts = useCallback(
    () =>
      listProducts({
        search,
        category,
        shop,
        brand,
        isActive,
        archived,
        inStock,
        minPrice: validMinPrice,
        maxPrice: priceRangeInvalid ? undefined : validMaxPrice,
        ordering,
        page,
        pageSize: PAGE_SIZE,
      }),
    [search, category, shop, brand, isActive, archived, inStock, validMinPrice, validMaxPrice, priceRangeInvalid, ordering, page],
  )
  const { data, error, errorStatus, loading, reload } = useAsync(loadProducts)

  const hasFilters = PRODUCT_FILTER_KEYS.some((key) => searchParams.has(key))
  const clearFilters = () => clearParams(PRODUCT_FILTER_KEYS)

  const changeView = (next: ViewMode) => {
    setView(next)
    try {
      window.localStorage.setItem(VIEW_STORAGE_KEY, next)
    } catch {
      // Storage can be unavailable (private mode); the choice then lasts for this visit only.
    }
  }

  const totalLabel =
    stats?.total !== null && stats?.total !== undefined
      ? `${stats.total} ${stats.total === 1 ? 'product' : 'products'} total`
      : null

  return (
    <div className="product-management">
      <PageHeader
        title="Product management"
        badge={totalLabel && <span className="page-title-count">{totalLabel}</span>}
        actions={
          <>
            <ProductFilterMenu
              values={{
                search,
                category,
                brand,
                status: productStatusValue({ isActive, archived }),
                inStock,
                minPrice,
                maxPrice,
              }}
              categories={categories}
              categoryLabel={adminCategoryLabel}
            />
            <ProductSortMenu
              value={ordering ?? 'newest'}
              onChange={(value) => updateParams({ ordering: value === 'newest' ? null : value })}
            />
            <ProductViewToggle view={view} onChange={changeView} />
          </>
        }
      />

      <ProductStats
        stats={stats}
        selected={archived ? null : selectedStat(isActive, inStock)}
        onSelect={(filter) => updateParams(STAT_FILTERS[filter])}
      />

      {shop && (
        <div className="filter-chips">
          <ShopFilterChip shopId={shop} onClear={() => updateParams({ shop: null })} />
        </div>
      )}

      {loading && <PageLoader label="Loading products" />}

      {error && (
        <Alert
          tone="error"
          title="We couldn't load the products."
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
          {data.results.length === 0 ? (
            <ProductsEmptyState filtered={hasFilters || shop !== undefined} onClear={hasFilters ? clearFilters : null} />
          ) : view === 'grid' ? (
            <ul className="product-grid" aria-label="Products">
              {data.results.map((product) => (
                <li key={product.id}>
                  <AdminProductCard product={product} />
                </li>
              ))}
            </ul>
          ) : (
            <Table caption="Products" columns={columns} rows={data.results} rowKey={(product) => product.id} />
          )}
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

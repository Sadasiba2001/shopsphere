import { useCallback } from 'react'
import { Link, useLocation } from 'react-router-dom'

import { Icon } from '../../../components/common/Icon'
import { PageHeader } from '../../../components/common/PageHeader'
import { PageLoader } from '../../../components/common/PageLoader'
import { Alert } from '../../../components/ui/Alert'
import { Button } from '../../../components/ui/Button'
import { Pagination } from '../../../components/ui/Pagination'
import { Table, type TableColumn } from '../../../components/ui/Table'
import { useAsync } from '../../../hooks/useAsync'
import { useFilterParams } from '../../../hooks/useFilterParams'
import { listMyProducts } from '../../../services/sellerProductService'
import type { ManagedProduct, Shop } from '../../../types'
import { UNASSIGNED_LABEL } from '../../../utils/categoryTree'
import { parseBoolean, parseId, parseOption, parsePage, parseText } from '../../../utils/queryParams'
import { ProductPrice } from '../../common/ProductPrice'
import { ProductThumb } from '../../common/ProductThumb'
import { ORDERING_OPTIONS, PRICE_PATTERN } from '../../common/productFilters'
import { parseProductStatus, productStatusValue } from '../../common/productStatus'
import { ProductStatusBadge } from '../../common/ProductStatusBadge'
import { StockBadge } from '../../common/StatusBadges'
import { SellingLockedNotice } from '../shop/SellingLockedNotice'
import { ShopRequired } from '../shop/ShopRequired'
import { useActiveCategories } from '../../common/useActiveCategories'
import { SellerProductFilters, SellerProductSort } from './SellerProductFilters'

const PAGE_SIZE = 20
const FILTER_KEYS = ['search', 'category', 'brand', 'is_active', 'in_stock', 'min_price', 'max_price']

const ORDERINGS = ORDERING_OPTIONS.map((option) => option.value)

const columns: TableColumn<ManagedProduct>[] = [
  {
    key: 'product',
    header: 'Product',
    render: (product) => (
      <div className="product-cell">
        <ProductThumb src={product.main_thumbnail} alt="" />
        <div>
          <Link to={`/seller/products/${product.id}`} className="cell-primary">
            {product.name}
          </Link>
          <div className="cell-secondary">SKU {product.sku}</div>
        </div>
      </div>
    ),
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
    hideOn: 'mobile',
    render: (product) => <ProductPrice product={product} />,
  },
  {
    key: 'stock',
    header: 'Stock',
    hideOn: 'mobile',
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
    render: (product) => (
      <Link to={`/seller/products/${product.id}`} className="btn btn-secondary">
        Manage
      </Link>
    ),
  },
]

function ProductList({ shop }: { shop: Shop }) {
  const { searchParams, updateParams, clearParams } = useFilterParams()
  const { categories } = useActiveCategories()
  const notice = (useLocation().state as { notice?: string } | null)?.notice

  const page = parsePage(searchParams.get('page'))
  const search = parseText(searchParams.get('search'))
  const category = parseId(searchParams.get('category'))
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
      listMyProducts({
        search,
        category,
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
    [search, category, brand, isActive, archived, inStock, validMinPrice, validMaxPrice, priceRangeInvalid, ordering, page],
  )
  const { data, error, errorStatus, loading, reload } = useAsync(loadProducts)
  const activeCount = FILTER_KEYS.filter((key) => searchParams.has(key)).length

  return (
    <div className="stack">
      <PageHeader
        title="Products"
        actions={
          <>
            <SellerProductFilters
              resetKey={searchParams.toString()}
              activeCount={activeCount}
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
              onApply={updateParams}
              onClear={() => clearParams(FILTER_KEYS)}
            />
            <SellerProductSort
              value={ordering ?? 'newest'}
              onChange={(value) => updateParams({ ordering: value === 'newest' ? null : value })}
            />
            {shop.can_sell && (
              <Link to="/seller/products/new" className="btn btn-primary">
                <Icon name="plus" size={18} />
                Add product
              </Link>
            )}
          </>
        }
      />

      {notice && <Alert tone="success">{notice}</Alert>}

      <SellingLockedNotice shop={shop} />

      <div>
        {loading && <PageLoader label="Loading products" />}

        {error && (
          <Alert
            tone="error"
            title="We couldn't load your products."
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
              caption="Your products"
              columns={columns}
              rows={data.results}
              rowKey={(product) => product.id}
              emptyMessage={
                activeCount > 0
                  ? 'No products match these filters.'
                  : shop.can_sell
                    ? 'You haven’t added any products yet. Use “Add product” to list your first one.'
                    : 'You haven’t added any products yet.'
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
    </div>
  )
}

export function SellerProductListPage() {
  return <ShopRequired>{(shop) => <ProductList shop={shop} />}</ShopRequired>
}

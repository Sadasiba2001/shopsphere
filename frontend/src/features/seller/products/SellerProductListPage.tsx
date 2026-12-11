import { useCallback } from 'react'
import { Link, useLocation } from 'react-router-dom'

import { CategoryFilterSelect } from '../../../components/common/CategoryFilterSelect'
import { FilterForm } from '../../../components/common/FilterForm'
import { Icon } from '../../../components/common/Icon'
import { PageHeader } from '../../../components/common/PageHeader'
import { PageLoader } from '../../../components/common/PageLoader'
import { Alert } from '../../../components/ui/Alert'
import { Button } from '../../../components/ui/Button'
import { Input, Select } from '../../../components/ui/Input'
import { Pagination } from '../../../components/ui/Pagination'
import { Table, type TableColumn } from '../../../components/ui/Table'
import { useAsync } from '../../../hooks/useAsync'
import { useFilterParams } from '../../../hooks/useFilterParams'
import { listMyProducts } from '../../../services/sellerProductService'
import type { ManagedProduct, ProductOrdering, Shop } from '../../../types'
import { UNASSIGNED_LABEL } from '../../../utils/categoryTree'
import { parseBoolean, parseId, parseOption, parsePage, parseText } from '../../../utils/queryParams'
import { ProductPrice } from '../../common/ProductPrice'
import { ProductThumb } from '../../common/ProductThumb'
import { PRODUCT_STATUS_OPTIONS, parseProductStatus } from '../../common/productStatus'
import { ProductStatusBadge } from '../../common/ProductStatusBadge'
import { StockBadge } from '../../common/StatusBadges'
import { SellingLockedNotice } from '../shop/SellingLockedNotice'
import { ShopRequired } from '../shop/ShopRequired'
import { useActiveCategories } from '../../common/useActiveCategories'

const PAGE_SIZE = 20
const PRICE_PATTERN = /^\d+(\.\d{1,2})?$/
const FILTER_KEYS = ['search', 'category', 'brand', 'is_active', 'in_stock', 'min_price', 'max_price', 'ordering']

const ORDERING_OPTIONS: { value: ProductOrdering; label: string }[] = [
  { value: 'newest', label: 'Newest first' },
  { value: 'oldest', label: 'Oldest first' },
  { value: 'name', label: 'Name A–Z' },
  { value: '-name', label: 'Name Z–A' },
  { value: 'price', label: 'Price: low to high' },
  { value: '-price', label: 'Price: high to low' },
]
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
  const hasFilters = FILTER_KEYS.some((key) => searchParams.has(key))

  return (
    <div className="stack">
      <PageHeader
        title="Products"
        actions={
          shop.can_sell && (
            <Link to="/seller/products/new" className="btn btn-primary">
              <Icon name="plus" size={18} />
              Add product
            </Link>
          )
        }
      />

      {notice && <Alert tone="success">{notice}</Alert>}

      <SellingLockedNotice shop={shop} />

      <div>
        <FilterForm
          resetKey={searchParams.toString()}
          label="Filter products"
          hasFilters={hasFilters}
          onApply={(values) =>
            updateParams({
              search: values.search,
              category: values.category,
              brand: values.brand,
              is_active: values.is_active,
              in_stock: values.in_stock,
              min_price: values.min_price,
              max_price: values.max_price,
              ordering: values.ordering,
            })
          }
          onClear={() => clearParams(FILTER_KEYS)}
        >
          <div className="filter-wide">
            <Input
              label="Search"
              name="search"
              type="search"
              defaultValue={search ?? ''}
              placeholder="Name, description or exact SKU"
              maxLength={100}
            />
          </div>
          <CategoryFilterSelect categories={categories} value={category} />
          <Input label="Brand" name="brand" defaultValue={brand ?? ''} maxLength={100} placeholder="Exact brand name" />
          <Select label="Status" name="is_active" defaultValue={searchParams.get('is_active') ?? ''}>
            <option value="">Active and inactive</option>
            {PRODUCT_STATUS_OPTIONS.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </Select>
          <Select label="Stock" name="in_stock" defaultValue={inStock === undefined ? '' : String(inStock)}>
            <option value="">Any stock</option>
            <option value="true">In stock</option>
            <option value="false">Out of stock</option>
          </Select>
          <div className="filter-pair">
            <Input
              label="Min price (₹)"
              name="min_price"
              inputMode="decimal"
              defaultValue={minPrice ?? ''}
              placeholder="0"
              error={minPrice && !validMinPrice ? 'Enter an amount like 499 or 499.50.' : undefined}
            />
            <Input
              label="Max price (₹)"
              name="max_price"
              inputMode="decimal"
              defaultValue={maxPrice ?? ''}
              placeholder="Any"
              error={
                maxPrice && !validMaxPrice
                  ? 'Enter an amount like 999 or 999.50.'
                  : priceRangeInvalid
                    ? 'Max price must be at least the min price.'
                    : undefined
              }
            />
          </div>
          <Select label="Sort by" name="ordering" defaultValue={ordering ?? 'newest'}>
            {ORDERING_OPTIONS.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </Select>
        </FilterForm>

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
                hasFilters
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

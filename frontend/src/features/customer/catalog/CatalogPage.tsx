import { Fragment, useCallback, useState } from 'react'
import { Link, useParams } from 'react-router-dom'

import { APP_NAME } from '../../../config/brand'
import { CategoryFilterSelect } from '../../../components/common/CategoryFilterSelect'
import { FilterForm } from '../../../components/common/FilterForm'
import { Icon } from '../../../components/common/Icon'
import { NotFound } from '../../../components/common/NotFound'
import { PageHeader } from '../../../components/common/PageHeader'
import { PageLoader } from '../../../components/common/PageLoader'
import { Alert } from '../../../components/ui/Alert'
import { Button } from '../../../components/ui/Button'
import { Input, Select } from '../../../components/ui/Input'
import { Pagination } from '../../../components/ui/Pagination'
import { useAsync } from '../../../hooks/useAsync'
import { useFilterParams } from '../../../hooks/useFilterParams'
import { listCatalogProducts, listCategoryProducts, listShopProducts } from '../../../services/catalogService'
import type { ProductOrdering } from '../../../types'
import { parseBoolean, parseId, parseOption, parsePage, parseText } from '../../../utils/queryParams'
import { ProductGrid } from './ProductGrid'
import { useStoreCategories } from './storeCategoriesState'

const PAGE_SIZE = 12
const PRICE_PATTERN = /^\d+(\.\d{1,2})?$/
const FILTER_KEYS = ['search', 'category', 'brand', 'in_stock', 'min_price', 'max_price']

const ORDERING_OPTIONS: { value: ProductOrdering; label: string }[] = [
  { value: 'newest', label: 'Newest first' },
  { value: 'price', label: 'Price: low to high' },
  { value: '-price', label: 'Price: high to low' },
  { value: 'name', label: 'Name: A to Z' },
  { value: '-name', label: 'Name: Z to A' },
]
const ORDERINGS = ORDERING_OPTIONS.map((option) => option.value)

interface CatalogProps {
  shopSlug?: string
  categorySlug?: string
}

function Catalog({ shopSlug, categorySlug }: CatalogProps) {
  const { searchParams, updateParams, clearParams } = useFilterParams()
  const { categories } = useStoreCategories()
  const [filtersOpen, setFiltersOpen] = useState(false)

  const page = parsePage(searchParams.get('page'))
  const search = parseText(searchParams.get('search'))
  const category = categorySlug ? undefined : parseId(searchParams.get('category'))
  const brand = parseText(searchParams.get('brand'))
  const inStock = parseBoolean(searchParams.get('in_stock'))
  const minPrice = parseText(searchParams.get('min_price'))
  const maxPrice = parseText(searchParams.get('max_price'))
  const ordering = parseOption(searchParams.get('ordering'), ORDERINGS)
  const validMinPrice = minPrice && PRICE_PATTERN.test(minPrice) ? minPrice : undefined
  const validMaxPrice = maxPrice && PRICE_PATTERN.test(maxPrice) ? maxPrice : undefined
  const priceRangeInvalid =
    validMinPrice !== undefined && validMaxPrice !== undefined && Number(validMinPrice) > Number(validMaxPrice)

  const loadProducts = useCallback(() => {
    const params = {
      search,
      category,
      brand,
      inStock,
      minPrice: validMinPrice,
      maxPrice: priceRangeInvalid ? undefined : validMaxPrice,
      ordering,
      page,
      pageSize: PAGE_SIZE,
    }
    if (categorySlug) {
      return listCategoryProducts(categorySlug, params)
    }
    return shopSlug ? listShopProducts(shopSlug, params) : listCatalogProducts(params)
  }, [shopSlug, categorySlug, search, category, brand, inStock, validMinPrice, validMaxPrice, priceRangeInvalid, ordering, page])
  const { data, error, errorStatus, loading, reload } = useAsync(loadProducts)

  if (shopSlug && errorStatus === 404 && page === 1) {
    return (
      <NotFound
        title="Shop not found"
        message={`This shop doesn't exist or isn't selling on ${APP_NAME} right now.`}
        backTo="/products"
        backLabel="Browse all products"
      />
    )
  }

  if (categorySlug && errorStatus === 404 && page === 1) {
    return (
      <NotFound
        title="Category not found"
        message="This category doesn't exist or isn't available right now."
        backTo="/products"
        backLabel="Browse all products"
      />
    )
  }

  const hasFilters = FILTER_KEYS.some((key) => searchParams.has(key))
  const currentCategory = categories.find((option) =>
    categorySlug ? option.slug === categorySlug : option.id === category,
  )
  const path = shopSlug ? [] : (currentCategory?.path ?? [])
  const subcategories = path.length > 0 ? categories.filter((option) => option.parent === currentCategory?.id) : []
  const shopName = data?.results[0]?.shop.name
  const title = shopSlug
    ? (shopName ?? 'Shop')
    : search
      ? `Results for “${search}”`
      : (currentCategory?.name ?? (categorySlug ? 'Category' : 'All products'))

  return (
    <div className="store-page">
      <PageHeader
        breadcrumbs={
          <>
            <Link to="/">Home</Link>
            <span aria-hidden="true">/</span>
            {shopSlug ? (
              <>
                <Link to="/products">Products</Link>
                <span aria-hidden="true">/</span>
                <span aria-current="page">{title}</span>
              </>
            ) : path.length > 0 ? (
              <>
                <Link to="/products">Products</Link>
                {path.map((step, index) => (
                  <Fragment key={step.id}>
                    <span aria-hidden="true">/</span>
                    {index < path.length - 1 ? (
                      <Link to={`/categories/${step.slug}`}>{step.name}</Link>
                    ) : (
                      <span aria-current="page">{step.name}</span>
                    )}
                  </Fragment>
                ))}
              </>
            ) : (
              <span aria-current="page">Products</span>
            )}
          </>
        }
        title={title}
      />

      {subcategories.length > 0 && (
        <nav className="category-links" aria-label={`Subcategories of ${currentCategory?.name}`}>
          {subcategories.map((option) => (
            <Link key={option.id} to={`/categories/${option.slug}`} className="category-link">
              {option.name}
            </Link>
          ))}
        </nav>
      )}

      <div className="catalog-layout">
        <aside className={`catalog-filters${filtersOpen ? ' is-open' : ''}`} aria-label="Product filters">
          <Button
            variant="secondary"
            className="catalog-filters-toggle"
            aria-expanded={filtersOpen}
            onClick={() => setFiltersOpen((current) => !current)}
          >
            <Icon name="search" size={18} />
            {filtersOpen ? 'Hide filters' : 'Show filters'}
          </Button>
          <div className="catalog-filters-panel">
            <FilterForm
              resetKey={searchParams.toString()}
              label="Filter products"
              hasFilters={hasFilters}
              onApply={(values) => {
                setFiltersOpen(false)
                updateParams({
                  search: values.search,
                  category: values.category,
                  brand: values.brand,
                  in_stock: values.in_stock,
                  min_price: values.min_price,
                  max_price: values.max_price,
                })
              }}
              onClear={() => clearParams(FILTER_KEYS)}
            >
              <Input
                label="Search"
                name="search"
                type="search"
                defaultValue={search ?? ''}
                placeholder="Name, brand or SKU"
                maxLength={100}
              />
              {!categorySlug && <CategoryFilterSelect categories={categories} value={category} />}
              <Input label="Brand" name="brand" defaultValue={brand ?? ''} maxLength={100} placeholder="Any brand" />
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
              <Select label="Availability" name="in_stock" defaultValue={inStock === undefined ? '' : String(inStock)}>
                <option value="">All products</option>
                <option value="true">In stock only</option>
              </Select>
            </FilterForm>
          </div>
        </aside>

        <div className="catalog-results">
          <div className="catalog-toolbar">
            <p className="catalog-count" aria-live="polite">
              {data ? (data.count === 1 ? '1 product' : `${data.count} products`) : ' '}
            </p>
            <div className="catalog-sort">
              <Select
                label="Sort by"
                value={ordering ?? 'newest'}
                onChange={(event) => updateParams({ ordering: event.target.value === 'newest' ? null : event.target.value })}
              >
                {ORDERING_OPTIONS.map((option) => (
                  <option key={option.value} value={option.value}>
                    {option.label}
                  </option>
                ))}
              </Select>
            </div>
          </div>

          {loading && <PageLoader label="Loading products" />}

          {error && (
            <Alert
              tone="error"
              title="We couldn't load products."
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

          {data &&
            (data.results.length > 0 ? (
              <>
                <ProductGrid products={data.results} label={title} />
                <Pagination
                  page={page}
                  pageSize={PAGE_SIZE}
                  count={data.count}
                  onPageChange={(nextPage) => updateParams({ page: nextPage })}
                />
              </>
            ) : (
              <div className="card empty-state">
                <Icon name="search" size={32} />
                <h2 className="card-title">{hasFilters ? 'No products match your filters' : `No products ${categorySlug ? 'in this category ' : ''}yet`}</h2>
                <p>
                  {hasFilters
                    ? 'Try a different search, or clear some filters to see more.'
                    : 'Products will appear here as soon as sellers add them.'}
                </p>
                {hasFilters && (
                  <Button variant="secondary" onClick={() => clearParams(FILTER_KEYS)}>
                    Clear filters
                  </Button>
                )}
              </div>
            ))}
        </div>
      </div>
    </div>
  )
}

export function CatalogPage() {
  return <Catalog />
}

export function CategoryProductsPage() {
  const { slug } = useParams()
  if (!slug) {
    return <NotFound title="Category not found" backTo="/products" backLabel="Browse all products" />
  }
  return <Catalog key={slug} categorySlug={slug} />
}

export function ShopProductsPage() {
  const { slug } = useParams()
  if (!slug) {
    return <NotFound title="Shop not found" backTo="/products" backLabel="Browse all products" />
  }
  return <Catalog key={slug} shopSlug={slug} />
}

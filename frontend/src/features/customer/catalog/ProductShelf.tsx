import { useCallback } from 'react'
import { Link } from 'react-router-dom'

import { PageLoader } from '../../../components/common/PageLoader'
import { Alert } from '../../../components/ui/Alert'
import { Button } from '../../../components/ui/Button'
import { useAsync } from '../../../hooks/useAsync'
import { listCatalogProducts, listShopProducts } from '../../../services/catalogService'
import type { CatalogProductCard, ProductOrdering } from '../../../types'
import { ProductGrid } from './ProductGrid'

interface ShelfHeading {
  title: string
  viewAllTo: string
  viewAllLabel?: string
  hideWhenEmpty?: boolean
}

interface ProductShelfViewProps extends ShelfHeading {
  products: CatalogProductCard[] | null
  loading: boolean
  error: string | null
  reload: () => void
  priorityCount?: number
}

interface ProductShelfProps extends ShelfHeading {
  category?: number
  shopSlug?: string
  ordering?: ProductOrdering
  limit: number
  excludeProductId?: number
}

export function ProductShelfView({
  title,
  viewAllTo,
  viewAllLabel = 'View all',
  hideWhenEmpty = false,
  products,
  loading,
  error,
  reload,
  priorityCount,
}: ProductShelfViewProps) {
  if (hideWhenEmpty && (error || (products && products.length === 0))) {
    return null
  }

  return (
    <section className="store-section" aria-label={title}>
      <div className="store-section-header">
        <div>
          <h2 className="section-title">{title}</h2>
        </div>
        {products && products.length > 0 && (
          <Link to={viewAllTo} className="store-section-link">
            {viewAllLabel}
          </Link>
        )}
      </div>
      {loading && <PageLoader label={`Loading ${title}`} />}
      {error && (
        <Alert
          tone="error"
          title="We couldn't load these products."
          action={
            <Button variant="secondary" onClick={reload}>
              Try again
            </Button>
          }
        >
          {error}
        </Alert>
      )}
      {products &&
        (products.length > 0 ? (
          <ProductGrid products={products} label={title} priorityCount={priorityCount} />
        ) : (
          <div className="card empty-state">
            <p>No products here yet. Check back soon.</p>
          </div>
        ))}
    </section>
  )
}

export function ProductShelf({
  category,
  shopSlug,
  ordering,
  limit,
  excludeProductId,
  ...heading
}: ProductShelfProps) {
  const loadProducts = useCallback(() => {
    const params = { category, ordering, pageSize: excludeProductId ? limit + 1 : limit }
    return shopSlug ? listShopProducts(shopSlug, params) : listCatalogProducts(params)
  }, [category, ordering, limit, shopSlug, excludeProductId])
  const { data, error, loading, reload } = useAsync(loadProducts)
  const products = data
    ? data.results.filter((product) => product.id !== excludeProductId).slice(0, limit)
    : null

  return <ProductShelfView {...heading} products={products} loading={loading} error={error} reload={reload} />
}

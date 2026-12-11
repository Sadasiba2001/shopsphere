import { useCallback } from 'react'
import { Link } from 'react-router-dom'

import { PageLoader } from '../../../components/common/PageLoader'
import { Alert } from '../../../components/ui/Alert'
import { Button } from '../../../components/ui/Button'
import { useAsync } from '../../../hooks/useAsync'
import { listCatalogProducts, listShopProducts } from '../../../services/catalogService'
import type { ProductOrdering } from '../../../types'
import { ProductGrid } from './ProductGrid'

interface ProductShelfProps {
  title: string
  viewAllTo: string
  viewAllLabel?: string
  category?: number
  shopSlug?: string
  ordering?: ProductOrdering
  limit: number
  excludeProductId?: number
  hideWhenEmpty?: boolean
}

export function ProductShelf({
  title,
  viewAllTo,
  viewAllLabel = 'View all',
  category,
  shopSlug,
  ordering,
  limit,
  excludeProductId,
  hideWhenEmpty = false,
}: ProductShelfProps) {
  const loadProducts = useCallback(() => {
    const params = { category, ordering, pageSize: excludeProductId ? limit + 1 : limit }
    return shopSlug ? listShopProducts(shopSlug, params) : listCatalogProducts(params)
  }, [category, ordering, limit, shopSlug, excludeProductId])
  const { data, error, loading, reload } = useAsync(loadProducts)
  const products = (data?.results ?? []).filter((product) => product.id !== excludeProductId).slice(0, limit)

  if (hideWhenEmpty && (error || (data && products.length === 0))) {
    return null
  }

  return (
    <section className="store-section" aria-label={title}>
      <div className="store-section-header">
        <div>
          <h2 className="section-title">{title}</h2>
        </div>
        {products.length > 0 && (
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
      {data &&
        (products.length > 0 ? (
          <ProductGrid products={products} label={title} />
        ) : (
          <div className="card empty-state">
            <p>No products here yet. Check back soon.</p>
          </div>
        ))}
    </section>
  )
}

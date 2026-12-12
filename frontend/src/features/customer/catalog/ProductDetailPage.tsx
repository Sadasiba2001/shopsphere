import { Fragment, useCallback } from 'react'
import { Link, useParams } from 'react-router-dom'

import { NotFound } from '../../../components/common/NotFound'
import { PageLoader } from '../../../components/common/PageLoader'
import { Alert } from '../../../components/ui/Alert'
import { Badge } from '../../../components/ui/Badge'
import { Button } from '../../../components/ui/Button'
import { useAsync } from '../../../hooks/useAsync'
import { getCatalogProduct } from '../../../services/catalogService'
import { ProductPrice } from '../../common/ProductPrice'
import { ProductRating } from '../../common/ProductRating'
import { ProductReviews } from '../reviews/ProductReviews'
import { WishlistButton } from '../wishlist/WishlistButton'
import { AddToCart } from './AddToCart'
import { AvailabilityBadge } from './AvailabilityBadge'
import { OptionPicker } from './OptionPicker'
import { ProductGallery } from './ProductGallery'
import { ProductShelf } from './ProductShelf'
import { missingChoice, useOptionChoice } from './useOptionChoice'

function ProductDetail({ slug }: { slug: string }) {
  const loadProduct = useCallback(() => getCatalogProduct(slug), [slug])
  const { data: product, error, errorStatus, loading, reload } = useAsync(loadProduct)

  const { choice, choose, selected } = useOptionChoice(product?.variants)

  if (loading) {
    return <PageLoader label="Loading product" />
  }

  if (errorStatus === 404) {
    return (
      <NotFound
        title="Product not available"
        message="This product doesn't exist or is no longer for sale."
        backTo="/products"
        backLabel="Browse products"
      />
    )
  }

  if (error || !product) {
    return (
      <Alert
        tone="error"
        title="We couldn't load this product."
        action={
          <Button variant="secondary" onClick={reload}>
            Try again
          </Button>
        }
      >
        {error}
      </Alert>
    )
  }

  return (
    <div className="store-page">
      <nav className="breadcrumbs" aria-label="Breadcrumb">
        <Link to="/">Home</Link>
        <span aria-hidden="true">/</span>
        <Link to="/products">Products</Link>
        <span aria-hidden="true">/</span>
        {product.category?.path.map((step) => (
          <Fragment key={step.id}>
            <Link to={`/categories/${step.slug}`}>{step.name}</Link>
            <span aria-hidden="true">/</span>
          </Fragment>
        ))}
        <span aria-current="page">{product.name}</span>
      </nav>

      <section className="card product-detail">
        <ProductGallery key={choice.color} images={product.images} productName={product.name} color={choice.color} />
        <div className="product-info">
          <div className="stack stack-sm">
            {product.category && (
              <Link to={`/categories/${product.category.slug}`} className="product-card-category">
                {product.category.name}
              </Link>
            )}
            <h1 className="page-title">{product.name}</h1>
            <p className="product-info-meta">
              {product.brand && (
                <>
                  Brand <strong>{product.brand}</strong>
                  <span aria-hidden="true"> · </span>
                </>
              )}
              Sold by <Link to={`/shops/${product.shop.slug}`}>{product.shop.name}</Link>
            </p>
          </div>
          <ProductRating product={product} />
          <div className="product-info-price">
            <ProductPrice product={product} />
            {product.discount_price && <Badge tone="success">On sale</Badge>}
          </div>
          <AvailabilityBadge inStock={selected ? selected.in_stock : product.in_stock} />
          {product.short_description && <p className="product-info-summary">{product.short_description}</p>}
          {product.has_options && <OptionPicker options={product.variants} choice={choice} onChoose={choose} />}
          <AddToCart
            key={selected?.id}
            product={product}
            option={selected}
            choiceHint={product.has_options && !selected ? missingChoice(product.variants, choice) : null}
          />
          <WishlistButton product={product} showLabel />
          <Link
            to="/assistant"
            state={{ product: { id: product.id, name: product.name } }}
            className="product-assistant-link"
          >
            Ask the AI assistant about this product
          </Link>
        </div>
      </section>

      {product.description && (
        <section className="card">
          <div className="card-header">
            <h2 className="card-title">About this product</h2>
          </div>
          <p className="text-pre-wrap">{product.description}</p>
        </section>
      )}

      <ProductReviews product={product} />

      <ProductShelf
        title={`More from ${product.shop.name}`}
        viewAllTo={`/shops/${product.shop.slug}`}
        viewAllLabel="Visit shop"
        shopSlug={product.shop.slug}
        limit={4}
        excludeProductId={product.id}
        hideWhenEmpty
      />
    </div>
  )
}

export function ProductDetailPage() {
  const { slug } = useParams()
  if (!slug) {
    return <NotFound title="Product not available" backTo="/products" backLabel="Browse products" />
  }
  return <ProductDetail key={slug} slug={slug} />
}

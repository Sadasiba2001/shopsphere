import { Link } from 'react-router-dom'

import { Icon } from '../../../components/common/Icon'
import type { CatalogProductCard } from '../../../types'
import { ProductPrice } from '../../common/ProductPrice'
import { ProductRating } from '../../common/ProductRating'
import { WishlistButton } from '../wishlist/WishlistButton'
import { AvailabilityBadge } from './AvailabilityBadge'

interface ProductCardProps {
  product: CatalogProductCard
  priority?: boolean
}

export function ProductCard({ product, priority = false }: ProductCardProps) {
  const productPath = `/products/${product.slug}`
  return (
    <article className="product-card">
      <Link to={productPath} className="product-card-media" tabIndex={-1} aria-hidden="true">
        {product.main_thumbnail ? (
          <img
            src={product.main_thumbnail}
            alt=""
            loading={priority ? 'eager' : 'lazy'}
            fetchPriority={priority ? 'high' : 'auto'}
            decoding="async"
          />
        ) : (
          <span className="product-card-placeholder">
            <Icon name="package" size={32} />
          </span>
        )}
      </Link>
      <WishlistButton product={product} />
      <div className="product-card-body">
        {product.category && <p className="product-card-category">{product.category.name}</p>}
        <h3 className="product-card-title">
          <Link to={productPath}>{product.name}</Link>
        </h3>
        <p className="product-card-shop">
          by <Link to={`/shops/${product.shop.slug}`}>{product.shop.name}</Link>
        </p>
        <ProductRating product={product} />
        <div className="product-card-footer">
          <span className="product-card-price">
            <ProductPrice product={product} />
          </span>
          <AvailabilityBadge inStock={product.in_stock} />
        </div>
      </div>
    </article>
  )
}

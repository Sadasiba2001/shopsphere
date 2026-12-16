import { Rating } from '../../components/common/Rating'
import type { CatalogProduct } from '../../types'

export function ProductRating({ product }: { product: Pick<CatalogProduct, 'average_rating' | 'review_count'> }) {
  if (!product.average_rating) {
    return null
  }
  return (
    <span className="product-rating">
      <Rating value={Number(product.average_rating)} />
      <span>
        {product.average_rating} ({product.review_count} {product.review_count === 1 ? 'review' : 'reviews'})
      </span>
    </span>
  )
}

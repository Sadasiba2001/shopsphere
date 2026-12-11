import { useCallback, useState } from 'react'
import { Link } from 'react-router-dom'

import { LoadError } from '../../../components/common/LoadError'
import { PageHeader } from '../../../components/common/PageHeader'
import { PageLoader } from '../../../components/common/PageLoader'
import { Alert } from '../../../components/ui/Alert'
import { Badge } from '../../../components/ui/Badge'
import { Button } from '../../../components/ui/Button'
import { Pagination } from '../../../components/ui/Pagination'
import { useAsync } from '../../../hooks/useAsync'
import { useFilterParams } from '../../../hooks/useFilterParams'
import { errorMessage } from '../../../services/api'
import { addCartItem } from '../../../services/cartService'
import { listWishlist } from '../../../services/wishlistService'
import type { WishlistItem, WishlistProduct } from '../../../types'
import { parsePage } from '../../../utils/queryParams'
import { ProductPrice } from '../../common/ProductPrice'
import { ProductThumb } from '../../common/ProductThumb'
import { useCart } from '../cart/cartState'
import { AvailabilityBadge } from '../catalog/AvailabilityBadge'
import { useWishlist } from '../wishlist/wishlistState'

const PAGE_SIZE = 12

interface Feedback {
  tone: 'success' | 'error'
  message: string
}

interface WishlistLineProps {
  item: WishlistItem
  busy: boolean
  onAddToCart: (product: WishlistProduct) => void
  onRemove: (product: WishlistProduct) => void
}

function WishlistLine({ item, busy, onAddToCart, onRemove }: WishlistLineProps) {
  const { product } = item
  return (
    <li className={item.is_available ? 'wishlist-line' : 'wishlist-line is-unavailable'}>
      <ProductThumb src={product.main_thumbnail} alt="" />
      <div className="checkout-line-info">
        {item.is_available ? (
          <Link to={`/products/${product.slug}`} className="cell-primary">
            {product.name}
          </Link>
        ) : (
          <span className="cell-primary">{product.name}</span>
        )}
        <span className="cell-secondary">Sold by {product.shop.name}</span>
        <ProductPrice product={{ ...product, effective_price: product.discount_price ?? product.price }} />
        <span>
          {item.is_available ? (
            <AvailabilityBadge inStock={product.in_stock} />
          ) : (
            <Badge tone="neutral">No longer available</Badge>
          )}
        </span>
      </div>
      <div className="table-actions">
        {item.is_available && product.in_stock && product.has_options && (
          <Link to={`/products/${product.slug}`} className="btn btn-primary" aria-label={`Choose options for ${product.name}`}>
            Choose options
          </Link>
        )}
        {item.is_available && product.in_stock && !product.has_options && (
          <Button disabled={busy} onClick={() => onAddToCart(product)} aria-label={`Add ${product.name} to cart`}>
            Add to cart
          </Button>
        )}
        <Button
          variant="secondary"
          disabled={busy}
          onClick={() => onRemove(product)}
          aria-label={`Remove ${product.name} from wishlist`}
        >
          Remove
        </Button>
      </div>
    </li>
  )
}

export function WishlistPage() {
  const { searchParams, updateParams } = useFilterParams()
  const page = parsePage(searchParams.get('page'))
  const loadItems = useCallback(() => listWishlist(page, PAGE_SIZE), [page])
  const { data, error, errorStatus, loading, reload } = useAsync(loadItems)
  const { remove } = useWishlist()
  const { setCart } = useCart()
  const [busy, setBusy] = useState(false)
  const [feedback, setFeedback] = useState<Feedback | null>(null)

  const run = async (action: () => Promise<string>) => {
    setBusy(true)
    setFeedback(null)
    try {
      setFeedback({ tone: 'success', message: await action() })
    } catch (failure) {
      setFeedback({ tone: 'error', message: errorMessage(failure) })
    } finally {
      setBusy(false)
    }
  }

  const handleRemove = (product: WishlistProduct) =>
    run(async () => {
      const message = await remove(product.id)
      if (data?.results.length === 1 && page > 1) {
        updateParams({ page: page - 1 })
      } else {
        reload()
      }
      return message
    })

  const handleAddToCart = (product: WishlistProduct) =>
    run(async () => {
      const result = await addCartItem(product.id, 1)
      setCart(result.cart)
      return `${product.name} was added to your cart.`
    })

  return (
    <div className="stack">
      <PageHeader title="My wishlist" />
      {feedback && (
        <Alert tone={feedback.tone} onDismiss={() => setFeedback(null)}>
          {feedback.message}
        </Alert>
      )}
      {loading && <PageLoader label="Loading your wishlist" />}
      {error && (
        <LoadError
          title="We couldn't load your wishlist."
          onRetry={reload}
          onFirstPage={errorStatus === 404 && page > 1 ? () => updateParams({ page: 1 }) : undefined}
        >
          {error}
        </LoadError>
      )}
      {data && data.count === 0 && (
        <div className="card empty-state">
          <p>Your wishlist is empty.</p>
          <Link to="/products" className="btn btn-primary">
            Browse products
          </Link>
        </div>
      )}
      {data && data.count > 0 && (
        <section className="card">
          <ul className="cart-lines">
            {data.results.map((item) => (
              <WishlistLine
                key={item.id}
                item={item}
                busy={busy}
                onAddToCart={handleAddToCart}
                onRemove={handleRemove}
              />
            ))}
          </ul>
          <Pagination
            page={page}
            pageSize={PAGE_SIZE}
            count={data.count}
            onPageChange={(nextPage) => updateParams({ page: nextPage })}
          />
        </section>
      )}
    </div>
  )
}

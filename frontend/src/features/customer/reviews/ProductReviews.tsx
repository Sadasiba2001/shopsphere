import { useCallback, useState } from 'react'

import { LoadError } from '../../../components/common/LoadError'
import { PageLoader } from '../../../components/common/PageLoader'
import { Alert } from '../../../components/ui/Alert'
import { Button } from '../../../components/ui/Button'
import { Pagination } from '../../../components/ui/Pagination'
import { useAsync } from '../../../hooks/useAsync'
import { useAuth } from '../../../hooks/useAuth'
import { getReviewStatus, listProductReviews } from '../../../services/reviewService'
import type { CatalogProduct, ReviewStatus } from '../../../types'
import { ReviewItem } from '../../common/ReviewItem'
import { OwnReviewActions } from './OwnReviewActions'
import { ReviewFormDialog } from './ReviewFormDialog'

const PAGE_SIZE = 5

interface OwnReviewProps {
  product: CatalogProduct
  onChanged: (message: string) => void
}

function OwnReview({ product, onChanged }: OwnReviewProps) {
  const loadStatus = useCallback((): Promise<ReviewStatus> => getReviewStatus(product.id), [product.id])
  const { data, error, reload } = useAsync(loadStatus)
  const [writing, setWriting] = useState(false)

  const handleChanged = (message: string) => {
    setWriting(false)
    reload()
    onChanged(message)
  }

  if (error) {
    return (
      <LoadError title="We couldn't check your review." onRetry={reload}>
        {error}
      </LoadError>
    )
  }
  if (data?.review) {
    return (
      <section aria-label="Your review">
        <h3 className="subheading">Your review</h3>
        <ul className="review-list">
          <ReviewItem review={data.review}>
            <OwnReviewActions review={data.review} onChanged={handleChanged} />
          </ReviewItem>
        </ul>
      </section>
    )
  }
  if (!data?.can_review) {
    return null
  }
  return (
    <div>
      <Button onClick={() => setWriting(true)}>Write a review</Button>
      {writing && (
        <ReviewFormDialog
          productId={product.id}
          productName={product.name}
          review={null}
          onSaved={(result) => handleChanged(result.message)}
          onClose={() => setWriting(false)}
        />
      )}
    </div>
  )
}

export function ProductReviews({ product }: { product: CatalogProduct }) {
  const { user } = useAuth()
  const [page, setPage] = useState(1)
  const [message, setMessage] = useState<string | null>(null)
  const loadReviews = useCallback(() => listProductReviews(product.slug, page, PAGE_SIZE), [product.slug, page])
  const { data, error, loading, reload } = useAsync(loadReviews)

  const handleChanged = (nextMessage: string) => {
    setMessage(nextMessage)
    setPage(1)
    reload()
  }

  return (
    <section className="card stack stack-sm" aria-label="Customer reviews">
      <h2 className="card-title">Customer reviews</h2>
      {message && (
        <Alert tone="success" onDismiss={() => setMessage(null)}>
          {message}
        </Alert>
      )}
      {user?.role === 'CUSTOMER' && <OwnReview product={product} onChanged={handleChanged} />}
      {loading && <PageLoader label="Loading reviews" />}
      {error && (
        <LoadError title="We couldn't load the reviews." onRetry={reload}>
          {error}
        </LoadError>
      )}
      {data && data.count === 0 && (
        <p className="text-muted">No reviews yet. Customers can review this product once it's delivered.</p>
      )}
      {data && data.count > 0 && (
        <>
          <ul className="review-list">
            {data.results.map((review) => (
              <ReviewItem key={review.id} review={review} />
            ))}
          </ul>
          <Pagination page={page} pageSize={PAGE_SIZE} count={data.count} onPageChange={setPage} />
        </>
      )}
    </section>
  )
}

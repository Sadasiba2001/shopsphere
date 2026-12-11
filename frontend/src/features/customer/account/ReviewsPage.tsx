import { useCallback, useState } from 'react'
import { Link } from 'react-router-dom'

import { LoadError } from '../../../components/common/LoadError'
import { PageHeader } from '../../../components/common/PageHeader'
import { PageLoader } from '../../../components/common/PageLoader'
import { Alert } from '../../../components/ui/Alert'
import { Pagination } from '../../../components/ui/Pagination'
import { useAsync } from '../../../hooks/useAsync'
import { useFilterParams } from '../../../hooks/useFilterParams'
import { listMyReviews } from '../../../services/reviewService'
import { parsePage } from '../../../utils/queryParams'
import { ReviewItem } from '../../common/ReviewItem'
import { OwnReviewActions } from '../reviews/OwnReviewActions'

const PAGE_SIZE = 10

export function ReviewsPage() {
  const { searchParams, updateParams } = useFilterParams()
  const page = parsePage(searchParams.get('page'))
  const loadReviews = useCallback(() => listMyReviews(page, PAGE_SIZE), [page])
  const { data, error, errorStatus, loading, reload } = useAsync(loadReviews)
  const [message, setMessage] = useState<string | null>(null)

  const handleChanged = (nextMessage: string) => {
    setMessage(nextMessage)
    reload()
  }

  return (
    <div className="stack">
      <PageHeader title="My reviews" />
      {message && (
        <Alert tone="success" onDismiss={() => setMessage(null)}>
          {message}
        </Alert>
      )}
      {loading && <PageLoader label="Loading your reviews" />}
      {error && (
        <LoadError
          title="We couldn't load your reviews."
          onRetry={reload}
          onFirstPage={errorStatus === 404 && page > 1 ? () => updateParams({ page: 1 }) : undefined}
        >
          {error}
        </LoadError>
      )}
      {data && data.count === 0 && (
        <div className="card empty-state">
          <p>You haven't written any reviews yet.</p>
          <Link to="/my-orders?status=DELIVERED" className="btn btn-primary">
            View delivered orders
          </Link>
        </div>
      )}
      {data && data.count > 0 && (
        <section className="card">
          <ul className="review-list">
            {data.results.map((review) => (
              <ReviewItem
                key={review.id}
                review={review}
                heading={<Link to={`/products/${review.product.slug}`}>{review.product.name}</Link>}
              >
                <OwnReviewActions review={review} onChanged={handleChanged} />
              </ReviewItem>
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

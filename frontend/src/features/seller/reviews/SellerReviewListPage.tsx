import { useCallback } from 'react'
import { Link } from 'react-router-dom'

import { FilterMenu } from '../../../components/common/FilterMenu'
import { LoadError } from '../../../components/common/LoadError'
import { PageHeader } from '../../../components/common/PageHeader'
import { PageLoader } from '../../../components/common/PageLoader'
import { SortMenu } from '../../../components/common/SortMenu'
import { parseRating } from '../../../components/common/ratingScale'
import { Alert } from '../../../components/ui/Alert'
import { Pagination } from '../../../components/ui/Pagination'
import { useAsync } from '../../../hooks/useAsync'
import { useFilterParams } from '../../../hooks/useFilterParams'
import { listSellerReviews } from '../../../services/reviewService'
import { parseOrdering, parsePage } from '../../../utils/queryParams'
import { RatingFilter } from '../../common/RatingFilter'
import { ReviewItem } from '../../common/ReviewItem'
import { RATING_SORT_OPTIONS } from '../../common/sortOptions'

const PAGE_SIZE = 20

export function SellerReviewListPage() {
  const { searchParams, updateParams } = useFilterParams()
  const page = parsePage(searchParams.get('page'))
  const ordering = parseOrdering(searchParams.get('ordering'), RATING_SORT_OPTIONS)
  const rating = parseRating(searchParams.get('rating'))
  const loadReviews = useCallback(
    () => listSellerReviews({ rating, ordering, page, pageSize: PAGE_SIZE }),
    [rating, ordering, page],
  )
  const { data, error, errorStatus, loading, reload } = useAsync(loadReviews)
  const shopMissing = errorStatus === 404 && page === 1

  return (
    <div className="stack">
      <PageHeader
        title="Reviews"
        actions={
          <>
            <FilterMenu label="Filter reviews" filterKeys={['rating']}>
              <RatingFilter rating={rating} />
            </FilterMenu>
            <SortMenu label="Sort reviews" options={RATING_SORT_OPTIONS} />
          </>
        }
      />
      {loading && <PageLoader label="Loading reviews" />}
      {shopMissing && (
        <Alert
          tone="info"
          title="Set up your shop first."
          action={
            <Link to="/seller/shop" className="btn btn-secondary">
              Go to my shop
            </Link>
          }
        >
          {error}
        </Alert>
      )}
      {error && !shopMissing && (
        <LoadError
          title="We couldn't load your reviews."
          onRetry={reload}
          onFirstPage={errorStatus === 404 ? () => updateParams({ page: 1 }) : undefined}
        >
          {error}
        </LoadError>
      )}
      {data && (
        <section className="card">
          {data.count === 0 ? (
            <p className="text-muted">{rating ? 'No reviews with this rating.' : 'No reviews yet.'}</p>
          ) : (
            <ul className="review-list">
              {data.results.map((review) => (
                <ReviewItem
                  key={review.id}
                  review={review}
                  heading={<Link to={`/seller/products/${review.product.id}`}>{review.product.name}</Link>}
                />
              ))}
            </ul>
          )}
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

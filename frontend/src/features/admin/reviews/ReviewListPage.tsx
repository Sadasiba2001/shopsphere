import { useCallback } from 'react'
import { Link } from 'react-router-dom'

import { FilterMenu } from '../../../components/common/FilterMenu'
import { LoadError } from '../../../components/common/LoadError'
import { PageHeader } from '../../../components/common/PageHeader'
import { PageLoader } from '../../../components/common/PageLoader'
import { SortMenu } from '../../../components/common/SortMenu'
import { Rating } from '../../../components/common/Rating'
import { parseRating } from '../../../components/common/ratingScale'
import { Badge } from '../../../components/ui/Badge'
import { Input, Select } from '../../../components/ui/Input'
import { Pagination } from '../../../components/ui/Pagination'
import { Table, type TableColumn } from '../../../components/ui/Table'
import { useAsync } from '../../../hooks/useAsync'
import { useFilterParams } from '../../../hooks/useFilterParams'
import { listAdminReviews } from '../../../services/adminReviewService'
import type { AdminReview } from '../../../types'
import { formatDateTime } from '../../../utils/formatDate'
import { parseBoolean, parseOrdering, parsePage, parseText } from '../../../utils/queryParams'
import { RatingFilter } from '../../common/RatingFilter'
import { RATING_SORT_OPTIONS } from '../../common/sortOptions'

const PAGE_SIZE = 20
const FILTER_KEYS = ['search', 'rating', 'is_active']

const columns: TableColumn<AdminReview>[] = [
  {
    key: 'review',
    header: 'Review',
    render: (review) => (
      <>
        <div className="review-header">
          <Rating value={review.rating} />
          <span className="cell-primary">{review.title || review.comment.slice(0, 80) || 'No text'}</span>
        </div>
        <div className="cell-secondary">{formatDateTime(review.created_at)}</div>
      </>
    ),
  },
  {
    key: 'product',
    header: 'Product',
    render: (review) => <Link to={`/admin/products/${review.product.id}`}>{review.product.name}</Link>,
  },
  { key: 'customer', header: 'Customer', hideOn: 'tablet', render: (review) => review.customer.email },
  {
    key: 'status',
    header: 'Status',
    render: (review) => (
      <Badge tone={review.is_active ? 'success' : 'neutral'}>{review.is_active ? 'Active' : 'Deactivated'}</Badge>
    ),
  },
  {
    key: 'actions',
    header: 'Actions',
    align: 'right',
    render: (review) => (
      <Link to={`/admin/reviews/${review.id}`} className="btn btn-secondary">
        View
      </Link>
    ),
  },
]

export function ReviewListPage() {
  const { searchParams, updateParams } = useFilterParams()
  const page = parsePage(searchParams.get('page'))
  const ordering = parseOrdering(searchParams.get('ordering'), RATING_SORT_OPTIONS)
  const search = parseText(searchParams.get('search'))
  const rating = parseRating(searchParams.get('rating'))
  const isActive = parseBoolean(searchParams.get('is_active'))
  const loadReviews = useCallback(
    () => listAdminReviews({ search, rating, isActive, ordering, page, pageSize: PAGE_SIZE }),
    [search, rating, isActive, ordering, page],
  )
  const { data, error, errorStatus, loading, reload } = useAsync(loadReviews)
  const hasFilters = FILTER_KEYS.some((key) => searchParams.has(key))

  return (
    <div>
      <PageHeader
        title="Reviews"
        actions={
          <>
            <FilterMenu label="Filter reviews" filterKeys={FILTER_KEYS}>
              <Input
                label="Search"
                name="search"
                defaultValue={search ?? ''}
                maxLength={100}
                placeholder="Review text or product"
              />
              <RatingFilter rating={rating} />
              <Select label="Status" name="is_active" defaultValue={isActive === undefined ? '' : String(isActive)}>
                <option value="">All statuses</option>
                <option value="true">Active</option>
                <option value="false">Deactivated</option>
              </Select>
            </FilterMenu>
            <SortMenu label="Sort reviews" options={RATING_SORT_OPTIONS} />
          </>
        }
      />
      {loading && <PageLoader label="Loading reviews" />}
      {error && (
        <LoadError
          title="We couldn't load the reviews."
          onRetry={reload}
          onFirstPage={errorStatus === 404 && page > 1 ? () => updateParams({ page: 1 }) : undefined}
        >
          {error}
        </LoadError>
      )}
      {data && (
        <>
          <Table
            caption="Reviews"
            columns={columns}
            rows={data.results}
            rowKey={(review) => review.id}
            emptyMessage={hasFilters ? 'No reviews match these filters.' : 'No reviews have been written yet.'}
          />
          <Pagination
            page={page}
            pageSize={PAGE_SIZE}
            count={data.count}
            onPageChange={(nextPage) => updateParams({ page: nextPage })}
          />
        </>
      )}
    </div>
  )
}

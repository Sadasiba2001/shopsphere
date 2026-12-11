import { useCallback, useState } from 'react'
import { Link, useParams } from 'react-router-dom'

import { ConfirmDialog } from '../../../components/common/ConfirmDialog'
import { DetailRow } from '../../../components/common/DetailRow'
import { LoadError } from '../../../components/common/LoadError'
import { NotFound } from '../../../components/common/NotFound'
import { PageHeader } from '../../../components/common/PageHeader'
import { PageLoader } from '../../../components/common/PageLoader'
import { Alert } from '../../../components/ui/Alert'
import { Badge } from '../../../components/ui/Badge'
import { Button } from '../../../components/ui/Button'
import { Table, type TableColumn } from '../../../components/ui/Table'
import { useAsync } from '../../../hooks/useAsync'
import { getAdminReview, moderateReview } from '../../../services/adminReviewService'
import { errorMessage } from '../../../services/api'
import type { ReviewModeration } from '../../../types'
import { formatDateTime } from '../../../utils/formatDate'
import { parseId } from '../../../utils/queryParams'
import { ReviewItem } from '../../common/ReviewItem'

const REASON_MAX_LENGTH = 500

const columns: TableColumn<ReviewModeration>[] = [
  { key: 'date', header: 'Date', render: (entry) => formatDateTime(entry.created_at) },
  { key: 'action', header: 'Action', render: (entry) => (entry.is_active ? 'Activated' : 'Deactivated') },
  { key: 'reason', header: 'Reason', render: (entry) => entry.reason || '—' },
  { key: 'admin', header: 'Admin', render: (entry) => entry.moderated_by?.email ?? '—' },
]

function ReviewDetail({ reviewId }: { reviewId: number }) {
  const loadReview = useCallback(() => getAdminReview(reviewId), [reviewId])
  const { data: review, error, errorStatus, loading, reload, setData } = useAsync(loadReview)
  const [confirming, setConfirming] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [actionError, setActionError] = useState<string | null>(null)
  const [message, setMessage] = useState<string | null>(null)

  if (loading) {
    return <PageLoader label="Loading review" />
  }
  if (errorStatus === 404) {
    return <NotFound title="Review not found" backTo="/admin/reviews" backLabel="Back to reviews" />
  }
  if (error || !review) {
    return (
      <LoadError title="We couldn't load this review." onRetry={reload}>
        {error}
      </LoadError>
    )
  }

  const activate = !review.is_active
  const actionLabel = activate ? 'Activate review' : 'Deactivate review'

  const handleConfirm = async (reason: string) => {
    setSubmitting(true)
    setActionError(null)
    try {
      const result = await moderateReview(review.id, activate, reason)
      setData(result.review)
      setMessage(result.message)
      setConfirming(false)
    } catch (failure) {
      setActionError(errorMessage(failure))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="stack">
      <PageHeader
        breadcrumbs={
          <>
            <Link to="/admin/reviews">Reviews</Link>
            <span aria-hidden="true">/</span>
            <span aria-current="page">Review {review.id}</span>
          </>
        }
        title={`Review of ${review.product.name}`}
        badge={
          <Badge tone={review.is_active ? 'success' : 'neutral'}>{review.is_active ? 'Active' : 'Deactivated'}</Badge>
        }
        actions={
          <Button
            variant={activate ? 'success' : 'danger'}
            onClick={() => {
              setActionError(null)
              setConfirming(true)
            }}
          >
            {actionLabel}
          </Button>
        }
      />
      {message && (
        <Alert tone="success" onDismiss={() => setMessage(null)}>
          {message}
        </Alert>
      )}
      <div className="grid content-grid">
        <section className="card">
          <div className="card-header">
            <h2 className="card-title">Review</h2>
          </div>
          <ul className="review-list">
            <ReviewItem review={review} />
          </ul>
        </section>
        <section className="card">
          <div className="card-header">
            <h2 className="card-title">Details</h2>
          </div>
          <dl className="detail-list">
            <DetailRow label="Product">
              <Link to={`/admin/products/${review.product.id}`}>{review.product.name}</Link>
            </DetailRow>
            <DetailRow label="Shop">
              <Link to={`/admin/shops/${review.shop.id}`}>{review.shop.name}</Link>
            </DetailRow>
            <DetailRow label="Customer">
              <Link to={`/admin/users/${review.customer.id}`}>{review.customer.email}</Link>
            </DetailRow>
            <DetailRow label="Last updated">{formatDateTime(review.updated_at)}</DetailRow>
          </dl>
        </section>
      </div>
      <section aria-label="Moderation history">
        <h2 className="section-title">Moderation history</h2>
        <Table
          caption="Moderation history"
          columns={columns}
          rows={review.moderations}
          rowKey={(entry) => entry.id}
          emptyMessage="This review hasn't been moderated."
        />
      </section>
      {confirming && (
        <ConfirmDialog
          title={actionLabel}
          message={
            activate
              ? 'Customers will see this review again, and it will count towards the product rating.'
              : "Customers won't see this review, and it won't count towards the product rating."
          }
          confirmLabel={actionLabel}
          confirmVariant={activate ? 'success' : 'danger'}
          reasonField={{
            label: activate ? 'Reason (optional)' : 'Reason',
            maxLength: REASON_MAX_LENGTH,
            optional: activate,
            requiredMessage: 'Enter a reason. It is kept in the moderation history.',
          }}
          submitting={submitting}
          error={actionError}
          onConfirm={handleConfirm}
          onCancel={() => !submitting && setConfirming(false)}
        />
      )}
    </div>
  )
}

export function ReviewDetailPage() {
  const { reviewId } = useParams()
  const id = parseId(reviewId)
  if (!id) {
    return <NotFound title="Review not found" backTo="/admin/reviews" backLabel="Back to reviews" />
  }
  return <ReviewDetail key={id} reviewId={id} />
}

import { useState } from 'react'

import { ConfirmDialog } from '../../../components/common/ConfirmDialog'
import { errorMessage } from '../../../services/api'
import { deleteReview } from '../../../services/reviewService'
import type { CustomerReview } from '../../../types'

interface DeleteReviewDialogProps {
  review: CustomerReview
  onDeleted: (message: string) => void
  onClose: () => void
}

export function DeleteReviewDialog({ review, onDeleted, onClose }: DeleteReviewDialogProps) {
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const handleDelete = async () => {
    setSubmitting(true)
    setError(null)
    try {
      onDeleted(await deleteReview(review.id))
    } catch (failure) {
      setError(errorMessage(failure))
      setSubmitting(false)
    }
  }

  return (
    <ConfirmDialog
      title="Delete your review?"
      message={`Your review of ${review.product.name} will be removed. You can write a new one later.`}
      confirmLabel="Delete review"
      confirmVariant="danger"
      dismissLabel="Keep review"
      submitting={submitting}
      error={error}
      onConfirm={handleDelete}
      onCancel={() => !submitting && onClose()}
    />
  )
}

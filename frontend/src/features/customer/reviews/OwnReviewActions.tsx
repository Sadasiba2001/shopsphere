import { useState } from 'react'

import { Badge } from '../../../components/ui/Badge'
import { Button } from '../../../components/ui/Button'
import type { CustomerReview } from '../../../types'
import { DeleteReviewDialog } from './DeleteReviewDialog'
import { ReviewFormDialog } from './ReviewFormDialog'

interface OwnReviewActionsProps {
  review: CustomerReview
  onChanged: (message: string) => void
}

export function OwnReviewActions({ review, onChanged }: OwnReviewActionsProps) {
  const [dialog, setDialog] = useState<'edit' | 'delete' | null>(null)
  const closeDialog = () => setDialog(null)
  const handleChanged = (message: string) => {
    closeDialog()
    onChanged(message)
  }

  return (
    <>
      {!review.is_active && (
        <p className="cell-secondary">
          <Badge tone="warning">Hidden</Badge> A moderator hid this review, so other customers can't see it.
        </p>
      )}
      <div className="table-actions">
        <Button variant="secondary" onClick={() => setDialog('edit')} aria-label={`Edit review of ${review.product.name}`}>
          Edit
        </Button>
        <Button
          variant="secondary"
          onClick={() => setDialog('delete')}
          aria-label={`Delete review of ${review.product.name}`}
        >
          Delete
        </Button>
      </div>
      {dialog === 'edit' && (
        <ReviewFormDialog
          productId={review.product.id}
          productName={review.product.name}
          review={review}
          onSaved={(result) => handleChanged(result.message)}
          onClose={closeDialog}
        />
      )}
      {dialog === 'delete' && <DeleteReviewDialog review={review} onDeleted={handleChanged} onClose={closeDialog} />}
    </>
  )
}

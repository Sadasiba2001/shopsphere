import { useState } from 'react'

import { errorMessage } from '../../../services/api'
import { getReviewStatus } from '../../../services/reviewService'
import type { OrderItem, ReviewStatus } from '../../../types'
import { ReviewFormDialog } from './ReviewFormDialog'

interface ReviewProductActionProps {
  item: OrderItem
  onSaved: (message: string) => void
}

export function ReviewProductAction({ item, onSaved }: ReviewProductActionProps) {
  const [status, setStatus] = useState<ReviewStatus | null>(null)
  const [opening, setOpening] = useState(false)
  const [failure, setFailure] = useState<string | null>(null)

  const openForm = async () => {
    setOpening(true)
    setFailure(null)
    try {
      setStatus(await getReviewStatus(item.product_id))
    } catch (error) {
      setFailure(errorMessage(error))
    } finally {
      setOpening(false)
    }
  }

  return (
    <>
      <button
        type="button"
        className="link-button"
        aria-label={`Review ${item.product_name}`}
        disabled={opening}
        onClick={openForm}
      >
        Review product
      </button>
      {failure && (
        <span className="field-error" role="alert">
          {failure}
        </span>
      )}
      {status && (
        <ReviewFormDialog
          productId={item.product_id}
          productName={item.product_name}
          review={status.review}
          onSaved={(result) => {
            setStatus(null)
            onSaved(result.message)
          }}
          onClose={() => setStatus(null)}
        />
      )}
    </>
  )
}

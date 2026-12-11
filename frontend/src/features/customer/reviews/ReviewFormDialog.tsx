import { useState, type FormEvent } from 'react'

import { RatingInput } from '../../../components/common/Rating'
import { Alert } from '../../../components/ui/Alert'
import { Button } from '../../../components/ui/Button'
import { Input, TextArea } from '../../../components/ui/Input'
import { Modal } from '../../../components/ui/Modal'
import { errorMessage } from '../../../services/api'
import { createReview, updateReview, type ReviewResult } from '../../../services/reviewService'
import type { CustomerReview } from '../../../types'

const FORM_ID = 'review-form'
const TITLE_MAX_LENGTH = 120
const COMMENT_MAX_LENGTH = 2000

interface ReviewFormDialogProps {
  productId: number
  productName: string
  review: CustomerReview | null
  onSaved: (result: ReviewResult) => void
  onClose: () => void
}

export function ReviewFormDialog({ productId, productName, review, onSaved, onClose }: ReviewFormDialogProps) {
  const [rating, setRating] = useState(review?.rating ?? 0)
  const [title, setTitle] = useState(review?.title ?? '')
  const [comment, setComment] = useState(review?.comment ?? '')
  const [ratingError, setRatingError] = useState<string | undefined>()
  const [failure, setFailure] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    if (rating === 0) {
      setRatingError('Choose a rating.')
      return
    }
    setSaving(true)
    setFailure(null)
    const input = { rating, title: title.trim(), comment: comment.trim() }
    try {
      onSaved(review ? await updateReview(review.id, input) : await createReview(productId, input))
    } catch (error) {
      setFailure(errorMessage(error))
      setSaving(false)
    }
  }

  return (
    <Modal
      title={review ? 'Edit your review' : 'Write a review'}
      onClose={onClose}
      closeDisabled={saving}
      footer={
        <>
          <Button variant="secondary" onClick={onClose} disabled={saving}>
            Cancel
          </Button>
          <Button type="submit" form={FORM_ID} loading={saving}>
            {review ? 'Save review' : 'Post review'}
          </Button>
        </>
      }
    >
      <form id={FORM_ID} className="stack stack-sm" onSubmit={handleSubmit} noValidate>
        <p>{productName}</p>
        <RatingInput
          value={rating}
          error={ratingError}
          onChange={(next) => {
            setRating(next)
            setRatingError(undefined)
          }}
        />
        <Input
          label="Title (optional)"
          value={title}
          maxLength={TITLE_MAX_LENGTH}
          onChange={(event) => setTitle(event.target.value)}
        />
        <TextArea
          label="Review (optional)"
          rows={5}
          value={comment}
          maxLength={COMMENT_MAX_LENGTH}
          onChange={(event) => setComment(event.target.value)}
          helperText={`${comment.length}/${COMMENT_MAX_LENGTH} characters`}
        />
        {failure && <Alert tone="error">{failure}</Alert>}
      </form>
    </Modal>
  )
}
